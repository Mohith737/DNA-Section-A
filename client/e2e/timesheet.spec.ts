import { test, expect } from "@playwright/test";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { TimesheetPageObject } from "./pages/TimesheetPageObject";

const startOfWeek = (date: Date) => {
  const start = new Date(date);
  const day = start.getDay();
  const diff = day === 0 ? -6 : 1 - day;
  start.setDate(start.getDate() + diff);
  start.setHours(0, 0, 0, 0);
  return start;
};

const addDays = (date: Date, days: number) => {
  const next = new Date(date);
  next.setDate(next.getDate() + days);
  return next;
};

/**
 * End-to-end tests for the Timesheet feature.
 *
 * Prerequisites:
 *   - Backend running on :8000 with ALLOW_IMPERSONATE=true and seed data
 *   - Frontend dev server running on :5173
 *
 * Each test run uses a unique user created by the Playwright global setup
 * which then impersonates that user via the admin API.
 *
 * Run: npm run test:e2e
 */

test.describe("Timesheet flow", () => {
  let timesheetPage: TimesheetPageObject;
  const thisDir = path.dirname(fileURLToPath(import.meta.url));

  async function readTotalMinutes(): Promise<number> {
    let total = 0;
    await expect
      .poll(
        async () => {
          const text = (await timesheetPage.summary.textContent()) ?? "";
          const match = text.match(/Total:\s*(\d+)\s*minutes/i);
          if (!match) {
            return null;
          }
          total = Number(match[1]);
          return total;
        },
        { timeout: 10_000 },
      )
      .not.toBeNull();
    return total;
  }

  async function materializeCsvFixture(name: string): Promise<string> {
    const fixturePath = path.resolve(thisDir, "fixtures", name);
    const raw = await fs.readFile(fixturePath, "utf8");
    const today = new Date().toISOString().slice(0, 10);
    const contents = raw.replaceAll("__TODAY__", today);
    const outputPath = path.join(os.tmpdir(), `${name}-${Date.now()}`);
    await fs.writeFile(outputPath, contents, "utf8");
    return outputPath;
  }

  test.beforeEach(async ({ page }) => {
    timesheetPage = new TimesheetPageObject(page);
  });

  test("1 — Login and see the timesheet page", async ({ page }) => {
    // Navigate to root — should land on the timesheet page
    await page.goto("/");

    // Should land on the timesheet page
    await timesheetPage.expectLoaded();
    await timesheetPage.expectStatus("Draft");

    // User info should be visible in the shell
    await expect(page.getByTestId("auth-user-name")).toBeVisible();
  });

  test("2 — Create a timesheet entry", async ({ page }) => {
    // Already authenticated via global setup
    await page.goto("/");
    await timesheetPage.expectLoaded();

    // Add an entry
    await timesheetPage.addEntry("120", "E2E test entry");

    // Wait for the entry to appear
    await expect(page.getByText("E2E test entry")).toBeVisible({ timeout: 10_000 });
  });

  test("3 — Edit a timesheet entry", async ({ page }) => {
    // Already authenticated via global setup
    await page.goto("/");
    await timesheetPage.expectLoaded();

    // Create an entry to edit
    await timesheetPage.addEntry("60", "Entry to edit");
    await expect(page.getByText("Entry to edit")).toBeVisible({ timeout: 10_000 });

    // Find the last edit button (icon button with EditIcon)
    const editButtons = page
      .locator(
        '[data-testid^="timesheet-entry-edit-"]:not([data-testid*="minutes"]):not([data-testid*="description"])',
      )
      .filter({ has: page.locator("svg") });
    const lastEditButton = editButtons.last();
    await lastEditButton.click();

    // The edit minutes field should be visible - find the last one
    const editMinutesFields = page.locator(
      '[data-testid^="timesheet-entry-edit-minutes-"] input',
    );
    await editMinutesFields.last().fill("90");

    // Save
    const saveButtons = page.locator('[data-testid^="timesheet-entry-save-"]');
    await saveButtons.last().click();

    // Verify the updated value appears
    await expect(page.getByText("90 min")).toBeVisible({ timeout: 10_000 });
  });

  test("4 — Bulk upload valid CSV creates entries", async ({ page }) => {
    await page.goto("/");
    await timesheetPage.expectLoaded();

    const csvPath = await materializeCsvFixture("timesheet-bulk-valid.csv");
    await timesheetPage.uploadCsv(csvPath);

    await expect(timesheetPage.bulkUploadSuccess).toContainText("Created 2 entries.");
    await expect(page.getByText("Bulk valid row 1")).toBeVisible({ timeout: 10_000 });
    await expect(page.getByText("Bulk valid row 2")).toBeVisible({ timeout: 10_000 });
  });

  test("5 — Bulk upload invalid CSV shows errors and creates none", async ({ page }) => {
    await page.goto("/");
    await timesheetPage.expectLoaded();

    const totalBefore = await readTotalMinutes();

    const csvPath = await materializeCsvFixture("timesheet-bulk-invalid.csv");
    await timesheetPage.uploadCsv(csvPath);

    await expect(timesheetPage.bulkUploadErrors).toBeVisible();
    await expect(timesheetPage.bulkUploadErrors).toContainText("Unknown project");
    await expect(page.getByText("Invalid row")).toHaveCount(0);

    const totalAfter = await readTotalMinutes();
    expect(totalAfter).toBe(totalBefore);
  });

  test("6 — Submit the week", async ({ page }) => {
    await page.goto("/");
    await timesheetPage.expectLoaded();

    await timesheetPage.submitWeek();
    await timesheetPage.expectStatus("Submitted");
    await expect(timesheetPage.submitWeekButton).toBeDisabled();
  });

  test("7 — Export timesheet as CSV", async ({ page }) => {
    await page.goto("/");
    await timesheetPage.expectLoaded();

    await timesheetPage.goToPreviousWeek();
    await timesheetPage.goToPreviousWeek();
    await timesheetPage.expectLoaded();

    await timesheetPage.addEntry("30", "Exportable entry");
    await expect(page.getByText("Exportable entry")).toBeVisible({ timeout: 10_000 });

    const today = new Date();
    const format = (date: Date) => date.toISOString().slice(0, 10);
    const currentWeekStart = startOfWeek(today);
    const twoWeeksAgoStart = addDays(currentWeekStart, -14);
    const fromDate = format(twoWeeksAgoStart);
    const toDate = format(addDays(twoWeeksAgoStart, 6));

    const download = await timesheetPage.exportRange(fromDate, toDate);
    const downloadPath = await download.path();
    const content = downloadPath ? await fs.readFile(downloadPath, "utf8") : "";

    expect(content).toContain("Date,Type,Name,Hours,Minutes,Description,Week Status");
    expect(content).toContain("Exportable entry");
  });

  test("8 — Navigate between weeks and see correct status", async ({ page }) => {
    await page.goto("/");
    await timesheetPage.expectLoaded();

    const currentLabel = await timesheetPage.weekLabel.textContent();
    expect(currentLabel).not.toBeNull();

    await timesheetPage.goToPreviousWeek();
    await timesheetPage.goToPreviousWeek();
    await timesheetPage.expectLoaded();

    await timesheetPage.addEntry("45", "Previous week entry");
    await expect(page.getByText("Previous week entry")).toBeVisible({
      timeout: 10_000,
    });

    await timesheetPage.submitWeek();
    await timesheetPage.expectStatus("Submitted");
    await expect(timesheetPage.submitWeekButton).toBeDisabled();
    await expect(timesheetPage.addEntryButton).toBeDisabled();

    await timesheetPage.goToCurrentWeek();
    await timesheetPage.expectLoaded();
    if (currentLabel) {
      await expect(timesheetPage.weekLabel).toHaveText(currentLabel);
    }
  });

  test("9 — Submitted week blocks bulk upload", async ({ page }) => {
    await page.goto("/");
    await timesheetPage.expectLoaded();
    await timesheetPage.expectStatus("Submitted");

    await expect(timesheetPage.bulkUploadButton).toBeDisabled();
  });
});

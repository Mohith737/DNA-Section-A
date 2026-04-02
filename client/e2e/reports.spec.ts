import { expect, test } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { ReportsPageObject } from "./pages/ReportsPageObject";

const THIS_DIR = path.dirname(fileURLToPath(import.meta.url));
const AUTH_DIR = path.resolve(THIS_DIR, ".auth");
const MANAGER_STATE = path.resolve(AUTH_DIR, "manager-state.json");
const ADMIN_STATE = path.resolve(AUTH_DIR, "admin-state.json");

test.describe("Reports page", () => {
  test("employee can view analytics sections and adjust date range", async ({ page }) => {
    const reportsPage = new ReportsPageObject(page);
    await reportsPage.goto();
    await reportsPage.expectLoaded();

    await expect(page.getByTestId("reports-personal")).toBeVisible();
    await expect(page.getByTestId("reports-projects")).toBeVisible();
    await expect(page.getByTestId("reports-clients")).toBeVisible();
    await expect(page.getByTestId("reports-trends")).toBeVisible();
    await expect(reportsPage.trendsChart).toBeVisible();

    const responsePromise = page.waitForResponse((response) => {
      return (
        response.url().includes("/api/v1/reports/personal") &&
        response.url().includes("from=2026-01-01") &&
        response.url().includes("to=2026-01-31")
      );
    });

    await reportsPage.setCustomRange("2026-01-01", "2026-01-31");
    const response = await responsePromise;
    expect(response.status()).toBe(200);
  });

  test.describe("manager view", () => {
    test.use({ storageState: MANAGER_STATE });

    test("manager can view team sections", async ({ page }) => {
      const reportsPage = new ReportsPageObject(page);
      await reportsPage.goto();
      await reportsPage.expectLoaded();

      await expect(page.getByTestId("reports-team")).toBeVisible();
      await expect(page.getByTestId("reports-missing-timesheets")).toBeVisible();
    });
  });

  test.describe("admin expanded lists", () => {
    test.use({ storageState: ADMIN_STATE });

    test("show more toggle works when team list exceeds default limit", async ({ page }) => {
      const reportsPage = new ReportsPageObject(page);
      await reportsPage.goto();
      await reportsPage.expectLoaded();

      const showMoreButton = page.getByTestId("reports-team-show-more");
      if (await showMoreButton.count()) {
        await expect(showMoreButton).toHaveText("Show more");
        await showMoreButton.click();
        await expect(showMoreButton).toHaveText("Show less");
      } else {
        await expect(page.getByTestId("reports-team-table")).toBeVisible();
      }
    });
  });
});

import type { Page, Locator } from "@playwright/test";
import { expect } from "@playwright/test";

/**
 * Page Object for the Timesheet page.
 *
 * Provides high-level methods for interacting with the timesheet:
 * adding entries, editing, deleting, and submitting the week.
 *
 * Note: MUI TextField/Select render a wrapper `<div>` with the data-testid.
 * We chain `.locator('input')` to reach the actual input element for fill().
 */
export class TimesheetPageObject {
  readonly page: Page;
  readonly container: Locator;
  readonly statusBadge: Locator;
  readonly submitWeekButton: Locator;
  readonly prevWeekButton: Locator;
  readonly nextWeekButton: Locator;
  readonly currentWeekButton: Locator;
  readonly weekLabel: Locator;
  readonly summary: Locator;
  readonly entryForm: Locator;
  readonly entryList: Locator;
  readonly bulkUploadSection: Locator;
  readonly bulkUploadInput: Locator;
  readonly bulkUploadButton: Locator;
  readonly bulkUploadSuccess: Locator;
  readonly bulkUploadErrors: Locator;
  readonly exportFromInput: Locator;
  readonly exportToInput: Locator;
  readonly exportButton: Locator;
  readonly exportConfirmButton: Locator;

  /* Form fields — drill into the inner <input> for MUI TextFields */
  readonly workTypeSelect: Locator;
  readonly workItemSelect: Locator;
  readonly dateInput: Locator;
  readonly minutesInput: Locator;
  readonly descriptionInput: Locator;
  readonly addEntryButton: Locator;

  constructor(page: Page) {
    this.page = page;
    this.container = page.getByTestId("timesheet-page");
    this.statusBadge = page.getByTestId("timesheet-status");
    this.submitWeekButton = page.getByTestId("timesheet-submit-week");
    this.prevWeekButton = page.getByTestId("timesheet-week-prev");
    this.nextWeekButton = page.getByTestId("timesheet-week-next");
    this.currentWeekButton = page.getByTestId("timesheet-week-current");
    this.weekLabel = page.getByTestId("timesheet-week-label");
    this.summary = page.getByTestId("timesheet-summary");
    this.entryForm = page.getByTestId("timesheet-entry-form");
    this.entryList = page.getByTestId("timesheet-entry-list");
    this.bulkUploadSection = page.getByTestId("timesheet-bulk-upload");
    this.bulkUploadInput = page.getByTestId("timesheet-bulk-upload-input");
    this.bulkUploadButton = page.getByTestId("timesheet-bulk-upload-submit");
    this.bulkUploadSuccess = page.getByTestId("timesheet-bulk-upload-success");
    this.bulkUploadErrors = page.getByTestId("timesheet-bulk-upload-errors");

    this.workTypeSelect = page.getByTestId("timesheet-entry-work-type");
    this.workItemSelect = page.getByTestId("timesheet-entry-work-item");
    this.dateInput = page.getByTestId("timesheet-entry-date").locator("input");
    this.minutesInput = page.getByTestId("timesheet-entry-minutes").locator("input");
    this.descriptionInput = page.getByTestId("timesheet-entry-description").locator("input");
    this.addEntryButton = page.getByTestId("timesheet-entry-submit");

    this.exportFromInput = page.getByTestId("timesheet-export-from").locator("input");
    this.exportToInput = page.getByTestId("timesheet-export-to").locator("input");
    this.exportButton = page.getByTestId("timesheet-export-button");
    this.exportConfirmButton = page.getByTestId("timesheet-export-confirm");
  }

  /** Navigate to the timesheet page (root). */
  async goto() {
    await this.page.goto("/");
  }

  /** Wait for the timesheet page to be fully loaded. */
  async expectLoaded() {
    await this.container.waitFor({ state: "visible" });
  }

  /** Assert the week status badge text. */
  async expectStatus(status: "Draft" | "Submitted") {
    await expect(this.statusBadge).toHaveText(status);
  }

  /** Add a new timesheet entry via the form. */
  async addEntry(minutes: string, description: string) {
    await this.minutesInput.fill(minutes);
    await this.descriptionInput.fill(description);
    await this.addEntryButton.click();
  }

  /** Click edit on an entry, change minutes, save. */
  async editEntry(entryId: number, newMinutes: string) {
    await this.page
      .getByTestId(`timesheet-entry-edit-${entryId}`)
      .click();
    await this.page
      .getByTestId(`timesheet-entry-edit-minutes-${entryId}`)
      .locator("input")
      .fill(newMinutes);
    await this.page
      .getByTestId(`timesheet-entry-save-${entryId}`)
      .click();
  }

  /** Delete an entry by ID. */
  async deleteEntry(entryId: number) {
    await this.page
      .getByTestId(`timesheet-entry-delete-${entryId}`)
      .click();
  }

  /** Submit the current week. */
  async submitWeek() {
    await this.submitWeekButton.click();
  }

  async goToPreviousWeek() {
    await this.prevWeekButton.click();
  }

  async goToNextWeek() {
    await this.nextWeekButton.click();
  }

  async goToCurrentWeek() {
    await this.currentWeekButton.click();
  }

  /** Export entries for the provided date range and return the download handle. */
  async exportRange(fromDate: string, toDate: string) {
    await this.exportButton.click();
    await this.exportFromInput.fill(fromDate);
    await this.exportToInput.fill(toDate);
    const downloadPromise = this.page.waitForEvent("download");
    await this.exportConfirmButton.click();
    return downloadPromise;
  }

  /** Assert that the summary contains the expected total. */
  async expectTotalMinutes(expected: string) {
    await expect(this.summary).toContainText(expected);
  }

  /** Upload a CSV from filesystem. */
  async uploadCsv(filePath: string) {
    await this.bulkUploadInput.setInputFiles(filePath);
    await this.bulkUploadButton.click();
  }
}

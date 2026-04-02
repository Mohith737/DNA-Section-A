import type { Page, Locator } from "@playwright/test";
import { expect } from "@playwright/test";

/**
 * Page Object for the Holidays page.
 */
export class HolidaysPageObject {
  readonly page: Page;
  readonly container: Locator;
  readonly holidayItems: Locator;

  constructor(page: Page) {
    this.page = page;
    this.container = page.getByTestId("holidays-page");
    this.holidayItems = page.locator('[data-testid^="holiday-item-"]');
  }

  async goto() {
    await this.page.goto("/holidays");
  }

  async expectLoaded() {
    await this.container.waitFor({ state: "visible" });
  }

  async expectHasHolidays() {
    await expect(this.holidayItems.first()).toBeVisible();
  }
}

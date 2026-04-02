import { expect, type Page } from "@playwright/test";

export class ReportsPageObject {
  readonly page: Page;

  constructor(page: Page) {
    this.page = page;
  }

  get analyticsSection() {
    return this.page.getByTestId("reports-analytics");
  }

  get trendsChart() {
    return this.page.getByTestId("reports-trends-chart");
  }

  async goto() {
    await this.page.goto("/reports");
  }

  async expectLoaded() {
    await expect(this.analyticsSection).toBeVisible();
  }

  async setCustomRange(from: string, to: string) {
    await this.page.getByTestId("reports-preset-custom").click();
    await this.page.getByTestId("reports-from").fill(from);
    await this.page.getByTestId("reports-to").fill(to);
  }
}

import { test } from "@playwright/test";
import { HolidaysPageObject } from "./pages/HolidaysPageObject";

/**
 * End-to-end tests for the Holidays page.
 *
 * Prerequisites:
 *   - Backend running on :8000 with ALLOW_IMPERSONATE=true and seed data
 *   - Frontend dev server running on :5173
 */
test.describe("Holidays page", () => {
  let holidaysPage: HolidaysPageObject;

  test.beforeEach(async ({ page }) => {
    holidaysPage = new HolidaysPageObject(page);
  });

  test("1 — Load holidays page and see holidays", async () => {
    await holidaysPage.goto();
    await holidaysPage.expectLoaded();
    await holidaysPage.expectHasHolidays();
  });
});

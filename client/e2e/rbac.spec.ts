import { test, expect } from "@playwright/test";

/**
 * End-to-end tests for RBAC restrictions.
 */

test.describe("RBAC access", () => {
  test("employee cannot access admin pages", async ({ page }) => {
    await page.goto("/admin/users");
    await expect(page.getByText(/access denied/i)).toBeVisible();
  });

  test("employee cannot access manager or HR approvals", async ({ page }) => {
    await page.goto("/manager/approvals");
    await expect(page.getByText(/access denied/i)).toBeVisible();

    await page.goto("/hr/approvals");
    await expect(page.getByText(/access denied/i)).toBeVisible();

    await page.goto("/reports");
    await expect(page.getByTestId("reports-analytics")).toBeVisible();
  });
});

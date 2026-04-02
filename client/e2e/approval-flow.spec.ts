import { test, expect } from "@playwright/test";
import { TimesheetPageObject } from "./pages/TimesheetPageObject";
import path from "node:path";
import { fileURLToPath } from "node:url";

const THIS_DIR = path.dirname(fileURLToPath(import.meta.url));
const AUTH_DIR = path.resolve(THIS_DIR, ".auth");
const EMPLOYEE_STATE = path.resolve(AUTH_DIR, "storage-state.json");
const MANAGER_STATE = path.resolve(AUTH_DIR, "manager-state.json");
const HR_STATE = path.resolve(AUTH_DIR, "hr-state.json");

const EMPLOYEE_NAME = "E2E Test User";

const toDateValue = (date: Date) => date.toISOString().slice(0, 10);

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

test("submit -> manager approve -> HR approve", async ({ browser }) => {
  const employeeContext = await browser.newContext({ storageState: EMPLOYEE_STATE });
  const managerContext = await browser.newContext({ storageState: MANAGER_STATE });
  const hrContext = await browser.newContext({ storageState: HR_STATE });

  try {
    const employeePage = await employeeContext.newPage();
    const timesheetPage = new TimesheetPageObject(employeePage);
    await employeePage.goto("/");
    await timesheetPage.expectLoaded();
    await timesheetPage.goToPreviousWeek();
    await timesheetPage.expectLoaded();
    await timesheetPage.addEntry("60", "Manager approval entry");
    await timesheetPage.submitWeek();

    const currentWeekStart = startOfWeek(new Date());
    const previousWeekStart = addDays(currentWeekStart, -7);
    const previousWeekEnd = addDays(previousWeekStart, 6);
    const fromDate = toDateValue(previousWeekStart);
    const toDate = toDateValue(previousWeekEnd);

    const managerPage = await managerContext.newPage();
    await managerPage.goto("/manager/approvals");
    await managerPage.getByTestId("manager-approvals-from").fill(fromDate);
    await managerPage.getByTestId("manager-approvals-to").fill(toDate);
    const managerRow = managerPage.locator("tr", { hasText: EMPLOYEE_NAME }).first();
    await expect(managerRow).toBeVisible();
    await managerRow.getByRole("button", { name: "Approve" }).click();

    const hrPage = await hrContext.newPage();
    await hrPage.goto("/hr/approvals");
    await hrPage.getByTestId("hr-approvals-from").fill(fromDate);
    await hrPage.getByTestId("hr-approvals-to").fill(toDate);
    const hrRow = hrPage.locator("tr", { hasText: EMPLOYEE_NAME }).first();
    await expect(hrRow).toBeVisible();
    await hrRow.getByRole("button", { name: "Approve" }).click();
  } finally {
    await employeeContext.close();
    await managerContext.close();
    await hrContext.close();
  }
});

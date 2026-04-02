import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ThemeProvider } from "@mui/material/styles";
import { theme } from "../../../design-system/tokens";
import { TimesheetWeekNavigator } from "../TimesheetWeekNavigator";

function renderWithTheme(ui: React.ReactElement) {
  return render(<ThemeProvider theme={theme}>{ui}</ThemeProvider>);
}

describe("TimesheetWeekNavigator", () => {
  it("renders week label and navigation buttons", () => {
    renderWithTheme(
      <TimesheetWeekNavigator
        weekLabel="Feb 9, 2026 - Feb 15, 2026"
        isCurrentWeek={false}
        onPrevWeek={vi.fn()}
        onNextWeek={vi.fn()}
        onCurrentWeek={vi.fn()}
      />,
    );
    expect(screen.getByTestId("timesheet-week-label")).toHaveTextContent("Feb 9, 2026");
    expect(screen.getByTestId("timesheet-week-prev")).toBeVisible();
    expect(screen.getByTestId("timesheet-week-next")).toBeVisible();
    expect(screen.getByTestId("timesheet-week-current")).toBeVisible();
  });

  it("hides current week button when already on current week", () => {
    renderWithTheme(
      <TimesheetWeekNavigator
        weekLabel="This week"
        isCurrentWeek={true}
        onPrevWeek={vi.fn()}
        onNextWeek={vi.fn()}
        onCurrentWeek={vi.fn()}
      />,
    );
    expect(screen.queryByTestId("timesheet-week-current")).toBeNull();
  });

  it("fires navigation handlers", async () => {
    const onPrevWeek = vi.fn();
    const onNextWeek = vi.fn();
    const onCurrentWeek = vi.fn();

    renderWithTheme(
      <TimesheetWeekNavigator
        weekLabel="Week"
        isCurrentWeek={false}
        onPrevWeek={onPrevWeek}
        onNextWeek={onNextWeek}
        onCurrentWeek={onCurrentWeek}
      />,
    );

    await userEvent.click(screen.getByTestId("timesheet-week-prev"));
    await userEvent.click(screen.getByTestId("timesheet-week-next"));
    await userEvent.click(screen.getByTestId("timesheet-week-current"));

    expect(onPrevWeek).toHaveBeenCalledOnce();
    expect(onNextWeek).toHaveBeenCalledOnce();
    expect(onCurrentWeek).toHaveBeenCalledOnce();
  });
});

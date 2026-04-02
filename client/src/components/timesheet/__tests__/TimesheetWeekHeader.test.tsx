import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ThemeProvider } from "@mui/material/styles";
import { theme } from "../../../design-system/tokens";
import { TimesheetWeekHeader } from "../TimesheetWeekHeader";

function renderWithTheme(ui: React.ReactElement) {
  return render(<ThemeProvider theme={theme}>{ui}</ThemeProvider>);
}

describe("TimesheetWeekHeader", () => {
  it("displays week label and total minutes", () => {
    renderWithTheme(
      <TimesheetWeekHeader
        weekLabel="Feb 9, 2026 - Feb 15, 2026"
        status="draft"
        totalMinutes={480}
        isSubmitting={false}
        onSubmit={vi.fn()}
        weekDays={[
          { date: "2026-02-09", label: "Mon, Feb 9", isHoliday: false },
          { date: "2026-02-10", label: "Tue, Feb 10", isHoliday: true, holidayName: "Holiday" },
        ]}
        isCurrentWeek={true}
        onPrevWeek={vi.fn()}
        onNextWeek={vi.fn()}
        onCurrentWeek={vi.fn()}
      />,
    );
    expect(screen.getByText(/Feb 9, 2026/)).toBeInTheDocument();
    expect(screen.getByText(/480 minutes/)).toBeInTheDocument();
    expect(screen.getByText("Tue, Feb 10")).toBeInTheDocument();
  });

  it("disables submit button when already submitted", () => {
    renderWithTheme(
      <TimesheetWeekHeader
        weekLabel="Feb 9 - Feb 15"
        status="submitted"
        totalMinutes={0}
        isSubmitting={false}
        onSubmit={vi.fn()}
        weekDays={[
          { date: "2026-02-09", label: "Mon, Feb 9", isHoliday: false },
          { date: "2026-02-10", label: "Tue, Feb 10", isHoliday: false },
        ]}
        isCurrentWeek={false}
        onPrevWeek={vi.fn()}
        onNextWeek={vi.fn()}
        onCurrentWeek={vi.fn()}
      />,
    );
    expect(screen.getByTestId("timesheet-submit-week")).toBeDisabled();
  });

  it("calls onSubmit when button is clicked", async () => {
    const onSubmit = vi.fn();
    renderWithTheme(
      <TimesheetWeekHeader
        weekLabel="Feb 9 - Feb 15"
        status="draft"
        totalMinutes={0}
        isSubmitting={false}
        onSubmit={onSubmit}
        weekDays={[
          { date: "2026-02-09", label: "Mon, Feb 9", isHoliday: false },
          { date: "2026-02-10", label: "Tue, Feb 10", isHoliday: false },
        ]}
        isCurrentWeek={false}
        onPrevWeek={vi.fn()}
        onNextWeek={vi.fn()}
        onCurrentWeek={vi.fn()}
      />,
    );
    await userEvent.click(screen.getByTestId("timesheet-submit-week"));
    expect(onSubmit).toHaveBeenCalledOnce();
  });
});

import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ThemeProvider } from "@mui/material/styles";
import { theme } from "../../../design-system/tokens";
import { TimesheetExportDialog } from "../TimesheetExportDialog";

function renderWithTheme(ui: React.ReactElement) {
  return render(<ThemeProvider theme={theme}>{ui}</ThemeProvider>);
}

describe("TimesheetExportDialog", () => {
  it("opens dialog and calls onExport with selected range", async () => {
    const onExport = vi.fn();
    renderWithTheme(
      <TimesheetExportDialog
        initialFrom="2026-02-02"
        initialTo="2026-02-08"
        isExporting={false}
        onExport={onExport}
      />,
    );

    await userEvent.click(screen.getByTestId("timesheet-export-button"));
    expect(screen.getByTestId("timesheet-export-dialog")).toBeVisible();

    const fromInput = screen
      .getByTestId("timesheet-export-from")
      .querySelector("input");
    const toInput = screen
      .getByTestId("timesheet-export-to")
      .querySelector("input");

    await userEvent.clear(fromInput!);
    await userEvent.type(fromInput!, "2026-02-01");
    await userEvent.clear(toInput!);
    await userEvent.type(toInput!, "2026-02-09");

    await userEvent.click(screen.getByTestId("timesheet-export-confirm"));

    expect(onExport).toHaveBeenCalledWith("2026-02-01", "2026-02-09");
  });

  it("disables export when the range is invalid", async () => {
    renderWithTheme(
      <TimesheetExportDialog
        initialFrom="2026-02-10"
        initialTo="2026-02-01"
        isExporting={false}
        onExport={vi.fn()}
      />,
    );

    await userEvent.click(screen.getByTestId("timesheet-export-button"));
    expect(screen.getByTestId("timesheet-export-confirm")).toBeDisabled();
  });
});

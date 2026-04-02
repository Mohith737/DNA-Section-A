import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ThemeProvider } from "@mui/material/styles";
import { theme } from "../../../design-system/tokens";
import { TimesheetBulkUpload } from "../TimesheetBulkUpload";
import { ApiError } from "../../../lib/api";

function renderWithTheme(ui: React.ReactElement) {
  return render(<ThemeProvider theme={theme}>{ui}</ThemeProvider>);
}

describe("TimesheetBulkUpload", () => {
  it("renders input and upload button", () => {
    renderWithTheme(
      <TimesheetBulkUpload
        isDisabled={false}
        isUploading={false}
        onUpload={vi.fn()}
      />,
    );

    expect(screen.getByTestId("timesheet-bulk-upload-input")).toBeInTheDocument();
    expect(screen.getByTestId("timesheet-bulk-upload-submit")).toBeInTheDocument();
  });

  it("shows uploading state on button", () => {
    renderWithTheme(
      <TimesheetBulkUpload
        isDisabled={false}
        isUploading
        onUpload={vi.fn()}
      />,
    );

    expect(screen.getByTestId("timesheet-bulk-upload-submit")).toHaveTextContent("Uploading…");
  });

  it("renders row errors for 422 payload", async () => {
    const user = userEvent.setup();
    const onUpload = vi.fn().mockRejectedValue(
      new ApiError(422, "Unprocessable Entity", {
        error: { code: "bulk_validation_failed", message: "CSV validation failed" },
        file_errors: ["Missing required columns: minutes"],
        rows: [
          {
            row_number: 3,
            row: { project: "Unknown", date: "2026-02-11", hours: "1", minutes: "0" },
            errors: [{ field: "project", message: "Unknown project name" }],
          },
        ],
      }),
    );

    renderWithTheme(
      <TimesheetBulkUpload
        isDisabled={false}
        isUploading={false}
        onUpload={onUpload}
      />,
    );

    const file = new File(["project,date,hours,minutes"], "entries.csv", { type: "text/csv" });
    await user.upload(screen.getByTestId("timesheet-bulk-upload-input"), file);
    await user.click(screen.getByTestId("timesheet-bulk-upload-submit"));

    expect(screen.getByTestId("timesheet-bulk-upload-errors")).toBeInTheDocument();
    expect(screen.getByText("Missing required columns: minutes")).toBeInTheDocument();
    expect(screen.getByText("Row 3: project - Unknown project name")).toBeInTheDocument();
  });

  it("renders success summary", async () => {
    const user = userEvent.setup();
    const onUpload = vi.fn().mockResolvedValue({ created_count: 2, entries: [] });

    renderWithTheme(
      <TimesheetBulkUpload
        isDisabled={false}
        isUploading={false}
        onUpload={onUpload}
      />,
    );

    const file = new File(["project,date,hours,minutes"], "entries.csv", { type: "text/csv" });
    await user.upload(screen.getByTestId("timesheet-bulk-upload-input"), file);
    await user.click(screen.getByTestId("timesheet-bulk-upload-submit"));

    expect(screen.getByTestId("timesheet-bulk-upload-success")).toHaveTextContent("Created 2 entries.");
  });
});

import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import userEvent from "@testing-library/user-event";
import { ApprovalTable } from "../ApprovalTable";
import type { TimesheetApprovalWeek } from "../../../lib/api";
import { ThemeProvider } from "@mui/material/styles";
import { theme } from "../../../design-system/tokens";

const baseWeek: TimesheetApprovalWeek = {
  id: 1,
  user_id: 10,
  user_name: "Jamie Doe",
  user_email: "jamie@dna.example.com",
  week_start: "2026-02-10",
  status: "submitted",
  decision: "pending",
  approvals: [],
};

function renderWithTheme(ui: React.ReactElement) {
  return render(<ThemeProvider theme={theme}>{ui}</ThemeProvider>);
}

describe("ApprovalTable", () => {
  it("renders approvals and triggers actions", async () => {
    const onApprove = vi.fn();
    const onReject = vi.fn();
    const user = userEvent.setup();

    renderWithTheme(
      <ApprovalTable
        weeks={[baseWeek]}
        isLoading={false}
        onApprove={onApprove}
        onReject={onReject}
      />,
    );

    const approveButton = screen.getByTestId("approval-approve-1");
    const rejectButton = screen.getByTestId("approval-reject-1");

    await user.click(approveButton);
    expect(onApprove).toHaveBeenCalledWith(1, null);

    await user.click(rejectButton);
    expect(onReject).toHaveBeenCalledWith(1, null);
  });

  it("shows history when expanded", async () => {
    const user = userEvent.setup();
    const weekWithHistory: TimesheetApprovalWeek = {
      ...baseWeek,
      approvals: [
        {
          id: 99,
          action: "manager_approve",
          comment: "Looks good",
          actor_id: 2,
          actor_name: "Manager",
          created_at: "2026-02-10T10:00:00Z",
          from_status: "submitted",
          to_status: "manager_approved",
        },
      ],
    };

    renderWithTheme(
      <ApprovalTable
        weeks={[weekWithHistory]}
        isLoading={false}
        onApprove={() => undefined}
        onReject={() => undefined}
      />,
    );

    await user.click(screen.getByTestId("approval-history-toggle-1"));
    expect(screen.getByText(/looks good/i)).toBeInTheDocument();
  });
});

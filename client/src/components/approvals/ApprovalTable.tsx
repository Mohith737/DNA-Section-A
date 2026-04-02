import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { Fragment, useState } from "react";
import {
  DnaButton,
  DnaStatusBadge,
  DnaTable,
  DnaTableCell,
  DnaTableRow,
  DnaTextField,
} from "../../design-system";
import type { TimesheetApprovalWeek } from "../../lib/api";

const COLUMNS = [
  { key: "user", label: "Employee" },
  { key: "week", label: "Week Start" },
  { key: "status", label: "Status", width: 160 },
  { key: "decision", label: "Decision", width: 140 },
  { key: "actions", label: "Actions", width: 260 },
];

export type ApprovalTableProps = {
  weeks: TimesheetApprovalWeek[];
  isLoading: boolean;
  approvingWeekId?: number | null;
  rejectingWeekId?: number | null;
  onApprove: (weekId: number, comment?: string | null) => void;
  onReject: (weekId: number, comment?: string | null) => void;
  canActStatuses?: string[];
};

export function ApprovalTable({
  weeks,
  isLoading,
  approvingWeekId,
  rejectingWeekId,
  onApprove,
  onReject,
  canActStatuses = ["submitted", "manager_approved"],
}: ApprovalTableProps) {
  const [comments, setComments] = useState<Record<number, string>>({});
  const [expanded, setExpanded] = useState<Record<number, boolean>>({});

  if (isLoading) {
    return (
      <Typography variant="body2" color="text.secondary">
        Loading approvals…
      </Typography>
    );
  }

  if (!weeks.length) {
    return (
      <Typography variant="body2" color="text.secondary">
        No timesheet weeks found for the selected range.
      </Typography>
    );
  }

  return (
    <DnaTable columns={COLUMNS} data-testid="approvals-table">
      {weeks.map((week) => {
        const canAct = canActStatuses.includes(week.status);
        const isApproving = approvingWeekId === week.id;
        const isRejecting = rejectingWeekId === week.id;
        const comment = comments[week.id] ?? "";
        const isExpanded = expanded[week.id] ?? false;

        return (
          <Fragment key={week.id}>
            <DnaTableRow data-testid={`approval-week-${week.id}`}>
              <DnaTableCell>
                <Typography variant="subtitle2">{week.user_name}</Typography>
                <Typography variant="caption" color="text.secondary">
                  {week.user_email}
                </Typography>
              </DnaTableCell>
              <DnaTableCell>{week.week_start}</DnaTableCell>
              <DnaTableCell>
                <DnaStatusBadge status={week.status} />
              </DnaTableCell>
              <DnaTableCell>
                <DnaStatusBadge status={week.decision} />
              </DnaTableCell>
              <DnaTableCell>
                <Stack spacing={1}>
                  <DnaTextField
                    value={comment}
                    onChange={(e) =>
                      setComments((prev) => ({ ...prev, [week.id]: e.target.value }))
                    }
                    placeholder="Optional comment"
                    size="small"
                    fullWidth
                    inputProps={{ "data-testid": `approval-comment-${week.id}` }}
                  />
                  <Stack direction="row" spacing={1}>
                    <DnaButton
                      size="small"
                      disabled={!canAct || isApproving || isRejecting}
                      onClick={() => onApprove(week.id, comment || null)}
                      data-testid={`approval-approve-${week.id}`}
                    >
                      {isApproving ? "Approving…" : "Approve"}
                    </DnaButton>
                    <DnaButton
                      size="small"
                      variant="outlined"
                      color="inherit"
                      disabled={!canAct || isApproving || isRejecting}
                      onClick={() => onReject(week.id, comment || null)}
                      data-testid={`approval-reject-${week.id}`}
                    >
                      {isRejecting ? "Rejecting…" : "Reject"}
                    </DnaButton>
                    <DnaButton
                      size="small"
                      variant="text"
                      color="inherit"
                      onClick={() =>
                        setExpanded((prev) => ({ ...prev, [week.id]: !isExpanded }))
                      }
                      data-testid={`approval-history-toggle-${week.id}`}
                    >
                      {isExpanded ? "Hide history" : "View history"}
                    </DnaButton>
                  </Stack>
                </Stack>
              </DnaTableCell>
            </DnaTableRow>
            {isExpanded ? (
              <DnaTableRow>
                <DnaTableCell colSpan={COLUMNS.length}>
                  {week.approvals.length === 0 ? (
                    <Typography variant="body2" color="text.secondary">
                      No approval history yet.
                    </Typography>
                  ) : (
                    <Stack spacing={1}>
                      {week.approvals.map((approval) => (
                        <Stack
                          key={approval.id}
                          direction="row"
                          spacing={2}
                          sx={{ borderBottom: "1px solid", borderColor: "divider", pb: 1 }}
                        >
                          <Stack>
                            <Typography variant="subtitle2">
                              {approval.actor_name ?? "System"}
                            </Typography>
                            <Typography variant="caption" color="text.secondary">
                              {approval.action.replace(/_/g, " ")}
                            </Typography>
                            {approval.comment ? (
                              <Typography variant="body2" sx={{ mt: 0.5 }}>
                                {approval.comment}
                              </Typography>
                            ) : null}
                          </Stack>
                          <Stack sx={{ textAlign: "right", marginLeft: "auto" }}>
                            <Typography variant="caption" color="text.secondary">
                              {new Date(approval.created_at).toLocaleString()}
                            </Typography>
                            <Typography variant="caption" display="block">
                              {approval.from_status}{" -> "}{approval.to_status}
                            </Typography>
                          </Stack>
                        </Stack>
                      ))}
                    </Stack>
                  )}
                </DnaTableCell>
              </DnaTableRow>
            ) : null}
          </Fragment>
        );
      })}
    </DnaTable>
  );
}

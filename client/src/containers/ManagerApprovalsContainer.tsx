import Box from "@mui/material/Box";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import { useState } from "react";
import { useManagerApprovals } from "../data";
import { useManagerApproveWeek, useManagerRejectWeek } from "../data";
import { DnaAlert, DnaSection, DnaSelect, DnaTextField } from "../design-system";
import { addDays, startOfWeek, toDateInputValue } from "../lib/date";
import { ApprovalTable } from "../components/approvals/ApprovalTable";

const DECISIONS = [
  { value: "pending", label: "Pending" },
  { value: "approved", label: "Approved" },
  { value: "rejected", label: "Rejected" },
];

export function ManagerApprovalsContainer() {
  const [fromDate, setFromDate] = useState(() =>
    toDateInputValue(startOfWeek(new Date())),
  );
  const [toDate, setToDate] = useState(() =>
    toDateInputValue(addDays(startOfWeek(new Date()), 6)),
  );
  const [decision, setDecision] = useState("pending");

  const approvalsQuery = useManagerApprovals(fromDate, toDate);
  const approveWeek = useManagerApproveWeek();
  const rejectWeek = useManagerRejectWeek();

  const approvals = (approvalsQuery.data ?? []).filter((week) =>
    decision ? week.decision === decision : true,
  );

  return (
    <Box sx={{ display: "flex", flexDirection: "column", gap: 3 }}>
      <DnaSection title="Filters" data-testid="manager-approvals-filters">
        <Stack direction={{ xs: "column", sm: "row" }} spacing={2} flexWrap="wrap">
          <DnaTextField
            label="From"
            type="date"
            value={fromDate}
            onChange={(event) => setFromDate(event.target.value)}
            inputProps={{ "data-testid": "manager-approvals-from" }}
          />
          <DnaTextField
            label="To"
            type="date"
            value={toDate}
            onChange={(event) => setToDate(event.target.value)}
            inputProps={{ "data-testid": "manager-approvals-to" }}
          />
          <DnaSelect
            value={decision}
            onChange={(event) => setDecision(event.target.value as string)}
            inputLabel="Decision"
            minWidth={200}
          >
            {DECISIONS.map((option) => (
              <MenuItem key={option.value} value={option.value}>
                {option.label}
              </MenuItem>
            ))}
          </DnaSelect>
        </Stack>
        {approvalsQuery.isError ? (
          <DnaAlert severity="error" sx={{ mt: 2 }}>
            Unable to load manager approvals.
          </DnaAlert>
        ) : null}
      </DnaSection>

      <DnaSection title="Timesheet Approvals" data-testid="manager-approvals-list">
        <ApprovalTable
          weeks={approvals}
          isLoading={approvalsQuery.isLoading}
          approvingWeekId={approveWeek.variables?.weekId}
          rejectingWeekId={rejectWeek.variables?.weekId}
          canActStatuses={["submitted"]}
          onApprove={(weekId, comment) => approveWeek.mutate({ weekId, comment })}
          onReject={(weekId, comment) => rejectWeek.mutate({ weekId, comment })}
        />
      </DnaSection>
    </Box>
  );
}

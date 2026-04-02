import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetApprovalWeek } from "../../lib/api";
import { useProtectedQueryEnabled } from "./useProtectedQueryEnabled";

export function useManagerApprovals(fromDate: string, toDate: string, enabled = true) {
  const isEnabled = useProtectedQueryEnabled(Boolean(fromDate && toDate) && enabled);
  return useQuery({
    queryKey: ["manager-approvals", fromDate, toDate],
    queryFn: () =>
      api<TimesheetApprovalWeek[]>(
        `/api/v1/timesheets/approvals/manager?from=${fromDate}&to=${toDate}`,
      ),
    enabled: isEnabled,
  });
}

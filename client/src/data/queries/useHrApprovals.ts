import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetApprovalWeek } from "../../lib/api";
import { useProtectedQueryEnabled } from "./useProtectedQueryEnabled";

export function useHrApprovals(fromDate: string, toDate: string, enabled = true) {
  const isEnabled = useProtectedQueryEnabled(Boolean(fromDate && toDate) && enabled);
  return useQuery({
    queryKey: ["hr-approvals", fromDate, toDate],
    queryFn: () =>
      api<TimesheetApprovalWeek[]>(
        `/api/v1/timesheets/approvals/hr?from=${fromDate}&to=${toDate}`,
      ),
    enabled: isEnabled,
  });
}

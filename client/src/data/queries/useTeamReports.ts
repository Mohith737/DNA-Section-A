import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetSummary } from "../../lib/api";
import { useProtectedQueryEnabled } from "./useProtectedQueryEnabled";

export function useTeamReports(fromDate: string, toDate: string, enabled = true) {
  const isEnabled = useProtectedQueryEnabled(Boolean(fromDate && toDate) && enabled);
  return useQuery({
    queryKey: ["team-reports", fromDate, toDate],
    queryFn: () =>
      api<TimesheetSummary[]>(
        `/api/v1/reports/timesheets/team?from=${fromDate}&to=${toDate}`,
      ),
    enabled: isEnabled,
  });
}

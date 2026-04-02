import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetSummary } from "../../lib/api";
import { useProtectedQueryEnabled } from "./useProtectedQueryEnabled";

export function useReports(fromDate: string, toDate: string) {
  const enabled = useProtectedQueryEnabled(Boolean(fromDate && toDate));
  return useQuery({
    queryKey: ["reports", fromDate, toDate],
    queryFn: () =>
      api<TimesheetSummary[]>(
        `/api/v1/reports/timesheets?from=${fromDate}&to=${toDate}`,
      ),
    enabled,
  });
}

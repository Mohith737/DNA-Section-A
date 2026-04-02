import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetWeek } from "../../lib/api";
import { useProtectedQueryEnabled } from "./useProtectedQueryEnabled";

/**
 * Fetch timesheet week statuses for a given date range.
 */
export function useTimesheetWeeks(weekStart: string, weekEnd: string) {
  const enabled = useProtectedQueryEnabled(Boolean(weekStart && weekEnd));
  return useQuery({
    queryKey: ["timesheet-weeks", weekStart, weekEnd],
    queryFn: () =>
      api<TimesheetWeek[]>(
        `/api/v1/timesheets/weeks?from=${weekStart}&to=${weekEnd}`,
      ),
    enabled,
  });
}

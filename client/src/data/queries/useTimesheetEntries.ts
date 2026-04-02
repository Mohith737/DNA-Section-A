import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetEntry } from "../../lib/api";
import { useProtectedQueryEnabled } from "./useProtectedQueryEnabled";

/**
 * Fetch timesheet entries for a given date range.
 */
export function useTimesheetEntries(weekStart: string, weekEnd: string) {
  const enabled = useProtectedQueryEnabled(Boolean(weekStart && weekEnd));
  return useQuery({
    queryKey: ["timesheet-entries", weekStart, weekEnd],
    queryFn: () =>
      api<TimesheetEntry[]>(
        `/api/v1/timesheets/entries?from=${weekStart}&to=${weekEnd}`,
      ),
    enabled,
  });
}

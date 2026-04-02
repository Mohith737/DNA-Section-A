import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Holiday } from "../../lib/api";
import { useProtectedQueryEnabled } from "./useProtectedQueryEnabled";

type UseHolidaysOptions = {
  enabled?: boolean;
};

/**
 * Fetch holidays, optionally filtered by year.
 */
export function useHolidays(year?: number, options: UseHolidaysOptions = {}) {
  const query = year ? `?year=${year}` : "";
  const enabled = useProtectedQueryEnabled(options.enabled ?? true);
  return useQuery({
    queryKey: ["holidays", year ?? "all"],
    queryFn: () => api<Holiday[]>(`/api/v1/holidays${query}`),
    enabled,
  });
}

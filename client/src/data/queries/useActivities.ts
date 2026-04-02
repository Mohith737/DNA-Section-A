import { api } from "../../lib/api";
import type { Activity } from "../../lib/api";
import { useQuery } from "@tanstack/react-query";
import { useProtectedQueryEnabled } from "./useProtectedQueryEnabled";

/**
 * Fetch all activities.
 */
export function useActivities() {
  const enabled = useProtectedQueryEnabled();
  return useQuery({
    queryKey: ["activities"],
    queryFn: () => api<Activity[]>("/api/v1/activities"),
    enabled,
  });
}

import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Project } from "../../lib/api";
import { useProtectedQueryEnabled } from "./useProtectedQueryEnabled";

/**
 * Fetch all projects.
 */
export function useProjects() {
  const enabled = useProtectedQueryEnabled();
  return useQuery({
    queryKey: ["projects"],
    queryFn: () => api<Project[]>("/api/v1/projects"),
    enabled,
  });
}

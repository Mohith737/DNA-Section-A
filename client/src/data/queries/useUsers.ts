import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { UserRow } from "../../lib/api";
import { useProtectedQueryEnabled } from "./useProtectedQueryEnabled";

export function useUsers(enabled = true) {
  const isEnabled = useProtectedQueryEnabled(enabled);
  return useQuery({
    queryKey: ["users"],
    queryFn: () => api<UserRow[]>("/api/v1/users"),
    enabled: isEnabled,
  });
}

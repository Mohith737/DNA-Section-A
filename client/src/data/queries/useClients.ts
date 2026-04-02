import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Client } from "../../lib/api";
import { useProtectedQueryEnabled } from "./useProtectedQueryEnabled";

/**
 * Fetch all clients.
 */
export function useClients() {
  const enabled = useProtectedQueryEnabled();
  return useQuery({
    queryKey: ["clients"],
    queryFn: () => api<Client[]>("/api/v1/clients"),
    enabled,
  });
}

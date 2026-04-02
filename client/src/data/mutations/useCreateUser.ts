import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Role, UserRow } from "../../lib/api";

export type CreateUserPayload = {
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  manager_id?: number | null;
};

/**
 * Create a new user.
 */
export function useCreateUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateUserPayload) =>
      api<UserRow>("/api/v1/users", { body: JSON.stringify(payload) }, "POST"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["users"] });
    },
  });
}

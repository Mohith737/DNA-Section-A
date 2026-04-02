import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Role, UserRow } from "../../lib/api";

export type UpdateUserPayload = {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  manager_id?: number | null;
};

/**
 * Update an existing user.
 */
export function useUpdateUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...body }: UpdateUserPayload) =>
      api<UserRow>(`/api/v1/users/${id}`, { body: JSON.stringify(body) }, "PATCH"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["users"] });
    },
  });
}

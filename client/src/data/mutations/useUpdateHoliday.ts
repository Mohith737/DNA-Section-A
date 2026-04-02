import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Holiday } from "../../lib/api";

export type UpdateHolidayPayload = {
  id: number;
  name: string;
  date: string;
};

/**
 * Update an existing holiday.
 */
export function useUpdateHoliday() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...body }: UpdateHolidayPayload) =>
      api<Holiday>(`/api/v1/holidays/${id}`, { body: JSON.stringify(body) }, "PUT"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["holidays"] });
    },
  });
}

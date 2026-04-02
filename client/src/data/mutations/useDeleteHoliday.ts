import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";

/**
 * Delete a holiday.
 */
export function useDeleteHoliday() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (holidayId: number) =>
      api<{ status: string }>(`/api/v1/holidays/${holidayId}`, {}, "DELETE"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["holidays"] });
    },
  });
}

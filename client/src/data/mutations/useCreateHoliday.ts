import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Holiday } from "../../lib/api";

export type CreateHolidayPayload = {
  name: string;
  date: string;
};

/**
 * Create a new holiday.
 */
export function useCreateHoliday() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateHolidayPayload) =>
      api<Holiday>("/api/v1/holidays", { body: JSON.stringify(payload) }, "POST"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["holidays"] });
    },
  });
}

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetWeek } from "../../lib/api";

export type ManagerRejectionPayload = {
  weekId: number;
  comment?: string | null;
};

export function useManagerRejectWeek() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ weekId, comment }: ManagerRejectionPayload) =>
      api<TimesheetWeek>(
        `/api/v1/timesheets/weeks/${weekId}/manager-reject`,
        { body: JSON.stringify({ comment }) },
        "POST",
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["manager-approvals"] });
    },
  });
}

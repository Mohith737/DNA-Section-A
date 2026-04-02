import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetWeek } from "../../lib/api";

export type HrRejectionPayload = {
  weekId: number;
  comment?: string | null;
};

export function useHrRejectWeek() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ weekId, comment }: HrRejectionPayload) =>
      api<TimesheetWeek>(
        `/api/v1/timesheets/weeks/${weekId}/hr-reject`,
        { body: JSON.stringify({ comment }) },
        "POST",
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["hr-approvals"] });
    },
  });
}

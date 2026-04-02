import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetWeek } from "../../lib/api";

export type HrApprovalPayload = {
  weekId: number;
  comment?: string | null;
};

export function useHrApproveWeek() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ weekId, comment }: HrApprovalPayload) =>
      api<TimesheetWeek>(
        `/api/v1/timesheets/weeks/${weekId}/hr-approve`,
        { body: JSON.stringify({ comment }) },
        "POST",
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["hr-approvals"] });
    },
  });
}

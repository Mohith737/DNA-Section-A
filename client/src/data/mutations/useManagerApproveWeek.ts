import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetWeek } from "../../lib/api";

export type ManagerApprovalPayload = {
  weekId: number;
  comment?: string | null;
};

export function useManagerApproveWeek() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ weekId, comment }: ManagerApprovalPayload) =>
      api<TimesheetWeek>(
        `/api/v1/timesheets/weeks/${weekId}/manager-approve`,
        { body: JSON.stringify({ comment }) },
        "POST",
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["manager-approvals"] });
    },
  });
}

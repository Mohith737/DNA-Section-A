import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetBulkUploadSuccess } from "../../lib/api";

/**
 * Upload timesheet entries via CSV and refresh week entries on success.
 */
export function useBulkUploadEntries(weekStart: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      return api<TimesheetBulkUploadSuccess>(
        "/api/v1/timesheets/entries/bulk-upload",
        { body: formData },
        "POST",
      );
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["timesheet-entries", weekStart] });
    },
  });
}

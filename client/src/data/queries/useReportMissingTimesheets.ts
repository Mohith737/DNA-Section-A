import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { MissingTimesheetReport } from "../../lib/api";

type ReportQueryArgs = {
  fromDate: string;
  toDate: string;
  scope?: "self" | "team" | "org";
  employeeId?: number;
  enabled?: boolean;
};

const buildReportPath = (basePath: string, args: ReportQueryArgs): string => {
  const params = new URLSearchParams({
    from: args.fromDate,
    to: args.toDate,
  });
  if (args.scope) params.set("scope", args.scope);
  if (args.employeeId) params.set("employee_id", String(args.employeeId));
  return `${basePath}?${params.toString()}`;
};

export function useReportMissingTimesheets(args: ReportQueryArgs) {
  return useQuery({
    queryKey: ["report-missing-timesheets", args],
    queryFn: () =>
      api<MissingTimesheetReport[]>(
        buildReportPath("/api/v1/reports/missing-timesheets", args),
      ),
    enabled: Boolean(args.fromDate && args.toDate) && (args.enabled ?? true),
  });
}

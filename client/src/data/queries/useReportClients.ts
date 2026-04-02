import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { ClientReport } from "../../lib/api";

type ReportQueryArgs = {
  fromDate: string;
  toDate: string;
  scope?: "self" | "team" | "org";
  employeeId?: number;
  projectId?: number;
  clientId?: number;
};

const buildReportPath = (basePath: string, args: ReportQueryArgs): string => {
  const params = new URLSearchParams({
    from: args.fromDate,
    to: args.toDate,
  });
  if (args.scope) params.set("scope", args.scope);
  if (args.employeeId) params.set("employee_id", String(args.employeeId));
  if (args.projectId) params.set("project_id", String(args.projectId));
  if (args.clientId) params.set("client_id", String(args.clientId));
  return `${basePath}?${params.toString()}`;
};

export function useReportClients(args: ReportQueryArgs) {
  return useQuery({
    queryKey: ["report-clients", args],
    queryFn: () => api<ClientReport[]>(buildReportPath("/api/v1/reports/clients", args)),
    enabled: Boolean(args.fromDate && args.toDate),
  });
}

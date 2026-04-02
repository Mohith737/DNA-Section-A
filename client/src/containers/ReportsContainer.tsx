import Box from "@mui/material/Box";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import { useMemo, useState } from "react";
import {
  useClients,
  useProjects,
  useReportClients,
  useReportMissingTimesheets,
  useReportPersonal,
  useReportProjects,
  useReportTeam,
  useReportTrends,
  useTeamUsers,
  useUsers,
} from "../data";
import { Reports } from "../components/Reports";
import { DnaAlert, DnaButton, DnaSection, DnaSelect, DnaTextField } from "../design-system";
import { useAuth } from "../lib/auth";
import { startOfWeek, toDateInputValue } from "../lib/date";

type Preset = "this-week" | "this-month" | "custom";
type ReportScope = "self" | "team" | "org";

const thisWeekRange = () => {
  const start = startOfWeek(new Date());
  const end = new Date(start);
  end.setDate(end.getDate() + 6);
  return { from: toDateInputValue(start), to: toDateInputValue(end) };
};

const thisMonthRange = () => {
  const now = new Date();
  const start = new Date(now.getFullYear(), now.getMonth(), 1);
  const end = new Date(now.getFullYear(), now.getMonth() + 1, 0);
  return { from: toDateInputValue(start), to: toDateInputValue(end) };
};

const scopeOptionsByRole: Record<string, ReportScope[]> = {
  employee: ["self"],
  manager: ["self", "team"],
  hr: ["self", "team", "org"],
  admin: ["self", "team", "org"],
};

export function ReportsContainer() {
  const { data: user } = useAuth();
  const defaultScope = user?.role === "employee" ? "self" : "team";
  const [preset, setPreset] = useState<Preset>("this-week");
  const initialWeek = thisWeekRange();
  const [fromDate, setFromDate] = useState(initialWeek.from);
  const [toDate, setToDate] = useState(initialWeek.to);
  const [scope, setScope] = useState<ReportScope>(defaultScope);
  const [employeeId, setEmployeeId] = useState<number | undefined>(undefined);
  const [projectId, setProjectId] = useState<number | undefined>(undefined);
  const [clientId, setClientId] = useState<number | undefined>(undefined);

  const scopeOptions = scopeOptionsByRole[user?.role ?? "employee"] ?? ["self"];
  const showManagerSections = user?.role === "manager" || user?.role === "admin";

  const usersQuery = useUsers(user?.role === "admin");
  const teamUsersQuery = useTeamUsers(user?.role === "manager" || user?.role === "admin");
  const projectsQuery = useProjects();
  const clientsQuery = useClients();

  const employeeOptions = useMemo(() => {
    if (user?.role === "admin") {
      return usersQuery.data ?? [];
    }
    if (user?.role === "manager") {
      return teamUsersQuery.data ?? [];
    }
    return [];
  }, [teamUsersQuery.data, user?.role, usersQuery.data]);

  const commonArgs = {
    fromDate,
    toDate,
    scope,
    employeeId,
    projectId,
    clientId,
  };

  const personalQuery = useReportPersonal(commonArgs);
  const projectsReportQuery = useReportProjects(commonArgs);
  const clientsReportQuery = useReportClients(commonArgs);
  const trendsQuery = useReportTrends(commonArgs);
  const teamQuery = useReportTeam({
    ...commonArgs,
    enabled: showManagerSections,
  });
  const missingTimesheetsQuery = useReportMissingTimesheets({
    fromDate,
    toDate,
    scope,
    employeeId,
    enabled: showManagerSections,
  });

  const isLoading =
    personalQuery.isLoading ||
    projectsReportQuery.isLoading ||
    clientsReportQuery.isLoading ||
    trendsQuery.isLoading ||
    (showManagerSections && (teamQuery.isLoading || missingTimesheetsQuery.isLoading));
  const isError =
    personalQuery.isError ||
    projectsReportQuery.isError ||
    clientsReportQuery.isError ||
    trendsQuery.isError ||
    teamQuery.isError ||
    missingTimesheetsQuery.isError;

  const applyPreset = (nextPreset: Preset) => {
    setPreset(nextPreset);
    if (nextPreset === "this-week") {
      const range = thisWeekRange();
      setFromDate(range.from);
      setToDate(range.to);
      return;
    }
    if (nextPreset === "this-month") {
      const range = thisMonthRange();
      setFromDate(range.from);
      setToDate(range.to);
    }
  };

  return (
    <Box sx={{ display: "flex", flexDirection: "column", gap: 3 }}>
      <DnaSection title="Filters" data-testid="reports-filters">
        <Stack direction={{ xs: "column", sm: "row" }} spacing={2} flexWrap="wrap">
          <Stack direction="row" spacing={1}>
            <DnaButton
              size="small"
              variant={preset === "this-week" ? "contained" : "outlined"}
              onClick={() => applyPreset("this-week")}
              data-testid="reports-preset-this-week"
            >
              This week
            </DnaButton>
            <DnaButton
              size="small"
              variant={preset === "this-month" ? "contained" : "outlined"}
              onClick={() => applyPreset("this-month")}
              data-testid="reports-preset-this-month"
            >
              This month
            </DnaButton>
            <DnaButton
              size="small"
              variant={preset === "custom" ? "contained" : "outlined"}
              onClick={() => setPreset("custom")}
              data-testid="reports-preset-custom"
            >
              Custom
            </DnaButton>
          </Stack>

          <DnaTextField
            label="From"
            type="date"
            value={fromDate}
            onChange={(event) => {
              setPreset("custom");
              setFromDate(event.target.value);
            }}
            inputProps={{ "data-testid": "reports-from" }}
          />
          <DnaTextField
            label="To"
            type="date"
            value={toDate}
            onChange={(event) => {
              setPreset("custom");
              setToDate(event.target.value);
            }}
            inputProps={{ "data-testid": "reports-to" }}
          />

          <DnaSelect
            inputLabel="Scope"
            value={scope}
            onChange={(event) => setScope(event.target.value as ReportScope)}
            data-testid="reports-scope"
          >
            {scopeOptions.map((option) => (
              <MenuItem key={option} value={option}>
                {option}
              </MenuItem>
            ))}
          </DnaSelect>

          {(user?.role === "manager" || user?.role === "admin") && (
            <DnaSelect
              inputLabel="Employee"
              value={employeeId ?? ""}
              onChange={(event) => {
                const value = event.target.value;
                setEmployeeId(value ? Number(value) : undefined);
              }}
              data-testid="reports-employee-filter"
            >
              <MenuItem value="">All</MenuItem>
              {employeeOptions.map((item) => (
                <MenuItem key={item.id} value={item.id}>
                  {item.full_name}
                </MenuItem>
              ))}
            </DnaSelect>
          )}

          <DnaSelect
            inputLabel="Project"
            value={projectId ?? ""}
            onChange={(event) => {
              const value = event.target.value;
              setProjectId(value ? Number(value) : undefined);
            }}
            data-testid="reports-project-filter"
          >
            <MenuItem value="">All</MenuItem>
            {(projectsQuery.data ?? []).map((item) => (
              <MenuItem key={item.id} value={item.id}>
                {item.name}
              </MenuItem>
            ))}
          </DnaSelect>

          <DnaSelect
            inputLabel="Client"
            value={clientId ?? ""}
            onChange={(event) => {
              const value = event.target.value;
              setClientId(value ? Number(value) : undefined);
            }}
            data-testid="reports-client-filter"
          >
            <MenuItem value="">All</MenuItem>
            {(clientsQuery.data ?? []).map((item) => (
              <MenuItem key={item.id} value={item.id}>
                {item.name}
              </MenuItem>
            ))}
          </DnaSelect>
        </Stack>

        {isError ? (
          <DnaAlert severity="error" sx={{ mt: 2 }}>
            Unable to load reports for the selected range.
          </DnaAlert>
        ) : null}
      </DnaSection>

      <DnaSection title="Analytics" data-testid="reports-analytics">
        <Reports
          personal={personalQuery.data ?? null}
          projects={projectsReportQuery.data ?? []}
          clients={clientsReportQuery.data ?? []}
          trends={trendsQuery.data ?? []}
          team={teamQuery.data ?? []}
          missingTimesheets={missingTimesheetsQuery.data ?? []}
          isLoading={isLoading}
          showManagerSections={showManagerSections}
        />
      </DnaSection>
    </Box>
  );
}

import Box from "@mui/material/Box";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useMemo, useState } from "react";
import {
  DnaButton,
  DnaSelect,
  DnaTable,
  DnaTableCell,
  DnaTableRow,
  DnaTextField,
} from "../design-system";
import type {
  ClientReport,
  MissingTimesheetReport,
  PersonalReport,
  ProjectReport,
  TeamOverviewReport,
  TrendReport,
} from "../lib/api";

type ReportsProps = {
  personal: PersonalReport | null;
  projects: ProjectReport[];
  clients: ClientReport[];
  trends: TrendReport[];
  team: TeamOverviewReport[];
  missingTimesheets: MissingTimesheetReport[];
  isLoading: boolean;
  showManagerSections: boolean;
};

const PROJECT_COLUMNS = [
  { key: "project", label: "Project" },
  { key: "client", label: "Client" },
  { key: "hours", label: "Hours", width: 100 },
  { key: "billable", label: "Billable (h)", width: 130 },
  { key: "nonBillable", label: "Non-billable (h)", width: 150 },
];

const CLIENT_COLUMNS = [
  { key: "client", label: "Client" },
  { key: "hours", label: "Hours", width: 100 },
  { key: "projects", label: "Projects", width: 120 },
];

const TEAM_COLUMNS = [
  { key: "name", label: "Employee" },
  { key: "hours", label: "Hours", width: 90 },
  { key: "util", label: "Utilization %", width: 130 },
  { key: "submitted", label: "Submitted", width: 110 },
  { key: "approved", label: "Approved", width: 100 },
  { key: "missing", label: "Missing", width: 90 },
  { key: "status", label: "Status", width: 110 },
];

const MISSING_COLUMNS = [
  { key: "name", label: "Employee" },
  { key: "count", label: "Missing Weeks", width: 130 },
  { key: "weeks", label: "Week Starts" },
];

const toHours = (minutes: number): string => (minutes / 60).toFixed(2);
const TEAM_LIMIT = 10;
const MISSING_LIMIT = 10;

const textCellSx = {
  maxWidth: 220,
  overflow: "hidden",
  textOverflow: "ellipsis",
  whiteSpace: "nowrap",
  fontSize: "0.875rem",
};

type TeamStatusFilter = "all" | "submitted" | "approved" | "missing";

const normalizeTeamKey = (row: TeamOverviewReport): string =>
  row.user_id ? `id:${row.user_id}` : `email:${row.email.toLowerCase()}`;

const normalizeMissingKey = (row: MissingTimesheetReport): string =>
  row.user_id ? `id:${row.user_id}` : `email:${row.email.toLowerCase()}`;

const dedupeTeam = (rows: TeamOverviewReport[]): TeamOverviewReport[] => {
  const byKey = new Map<string, TeamOverviewReport>();
  for (const row of rows) {
    const key = normalizeTeamKey(row);
    const existing = byKey.get(key);
    if (!existing || row.logged_minutes > existing.logged_minutes) {
      byKey.set(key, row);
    }
  }
  return [...byKey.values()];
};

const dedupeMissing = (rows: MissingTimesheetReport[]): MissingTimesheetReport[] => {
  const byKey = new Map<string, MissingTimesheetReport>();
  for (const row of rows) {
    const key = normalizeMissingKey(row);
    const existing = byKey.get(key);
    if (!existing) {
      byKey.set(key, {
        ...row,
        missing_week_starts: [...new Set(row.missing_week_starts)].sort(),
      });
      continue;
    }
    const mergedWeeks = [
      ...new Set([...existing.missing_week_starts, ...row.missing_week_starts]),
    ].sort();
    byKey.set(key, {
      ...existing,
      full_name: existing.full_name || row.full_name,
      email: existing.email || row.email,
      missing_week_starts: mergedWeeks,
      missing_count: mergedWeeks.length,
    });
  }
  return [...byKey.values()];
};

function TrendsChart({ trends }: { trends: TrendReport[] }) {
  const width = 640;
  const height = 220;
  const padding = 24;
  const values = trends.map((row) => row.logged_minutes);
  const max = Math.max(...values, 1);
  const pointsSource =
    trends.length === 0
      ? [
          { week_start: "n/a", logged_minutes: 0 },
          { week_start: "n/a-2", logged_minutes: 0 },
        ]
      : trends;
  const stepX =
    pointsSource.length > 1 ? (width - padding * 2) / (pointsSource.length - 1) : 0;
  const points = pointsSource
    .map((row, index) => {
      const x = padding + index * stepX;
      const y = height - padding - (row.logged_minutes / max) * (height - padding * 2);
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <Stack spacing={1}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        width="100%"
        height={height}
        data-testid="reports-trends-chart"
      >
        <polyline fill="none" stroke="currentColor" strokeWidth="2" points={points} />
      </svg>
      <Stack direction="row" spacing={2} flexWrap="wrap">
        {trends.length ? (
          trends.map((row) => (
            <Typography key={row.week_start} variant="caption" color="text.secondary">
              {row.week_start}: {toHours(row.logged_minutes)}h
            </Typography>
          ))
        ) : (
          <Typography variant="caption" color="text.secondary">
            No trend data for the selected range.
          </Typography>
        )}
      </Stack>
    </Stack>
  );
}

export function Reports({
  personal,
  projects,
  clients,
  trends,
  team,
  missingTimesheets,
  isLoading,
  showManagerSections,
}: ReportsProps) {
  const [teamExpanded, setTeamExpanded] = useState(false);
  const [missingExpanded, setMissingExpanded] = useState(false);
  const [teamSearch, setTeamSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<TeamStatusFilter>("all");

  const normalizedTeam = useMemo(() => dedupeTeam(team), [team]);
  const normalizedMissing = useMemo(() => dedupeMissing(missingTimesheets), [missingTimesheets]);

  const filteredSortedTeam = useMemo(() => {
    const query = teamSearch.trim().toLowerCase();
    const filtered = normalizedTeam.filter((row) => {
      const matchesSearch =
        !query ||
        row.full_name.toLowerCase().includes(query) ||
        row.email.toLowerCase().includes(query);
      if (!matchesSearch) {
        return false;
      }
      if (statusFilter === "all") {
        return true;
      }
      const status = row.submission_status.toLowerCase();
      if (statusFilter === "submitted") {
        return status === "submitted";
      }
      if (statusFilter === "approved") {
        return status === "approved";
      }
      return status === "missing";
    });

    return filtered.sort((a, b) => {
      if (b.logged_minutes !== a.logged_minutes) {
        return b.logged_minutes - a.logged_minutes;
      }
      return a.full_name.localeCompare(b.full_name);
    });
  }, [normalizedTeam, statusFilter, teamSearch]);

  const shownTeamRows = teamExpanded ? filteredSortedTeam : filteredSortedTeam.slice(0, TEAM_LIMIT);
  const shownMissingRows = missingExpanded
    ? normalizedMissing
    : normalizedMissing.slice(0, MISSING_LIMIT);

  if (isLoading) {
    return (
      <Typography variant="body2" color="text.secondary">
        Loading reports...
      </Typography>
    );
  }

  return (
    <Stack spacing={3} data-testid="reports-dashboard">
      <Stack spacing={0.5} data-testid="reports-personal">
        <Typography variant="h6">Personal Utilization</Typography>
        {personal ? (
          <>
            <Typography variant="body2">
              Logged: {toHours(personal.logged_minutes)}h / Expected:{" "}
              {toHours(personal.expected_minutes)}h
            </Typography>
            <Typography variant="body2">
              Utilization: {personal.utilization_pct.toFixed(2)}%
            </Typography>
            <Typography variant="body2">
              Billable: {toHours(personal.billable_minutes)}h | Non-billable:{" "}
              {toHours(personal.non_billable_minutes)}h
            </Typography>
          </>
        ) : (
          <Typography variant="body2" color="text.secondary">
            No personal data for the selected range.
          </Typography>
        )}
      </Stack>

      <Stack spacing={1} data-testid="reports-projects">
        <Typography variant="h6">Project Breakdown</Typography>
        <Box sx={{ overflowX: "auto" }}>
          <DnaTable columns={PROJECT_COLUMNS} data-testid="reports-projects-table">
            {projects.map((row) => (
              <DnaTableRow key={row.project_id}>
                <DnaTableCell>
                  <Box component="span" title={row.project_name} sx={textCellSx}>
                    {row.project_name}
                  </Box>
                </DnaTableCell>
                <DnaTableCell>
                  <Box component="span" title={row.client_name} sx={textCellSx}>
                    {row.client_name}
                  </Box>
                </DnaTableCell>
                <DnaTableCell>{toHours(row.total_minutes)}</DnaTableCell>
                <DnaTableCell>{toHours(row.billable_minutes)}</DnaTableCell>
                <DnaTableCell>{toHours(row.non_billable_minutes)}</DnaTableCell>
              </DnaTableRow>
            ))}
          </DnaTable>
        </Box>
      </Stack>

      <Stack spacing={1} data-testid="reports-clients">
        <Typography variant="h6">Client Summary</Typography>
        <Box sx={{ overflowX: "auto" }}>
          <DnaTable columns={CLIENT_COLUMNS} data-testid="reports-clients-table">
            {clients.map((row) => (
              <DnaTableRow key={row.client_id}>
                <DnaTableCell>
                  <Box component="span" title={row.client_name} sx={textCellSx}>
                    {row.client_name}
                  </Box>
                </DnaTableCell>
                <DnaTableCell>{toHours(row.total_minutes)}</DnaTableCell>
                <DnaTableCell>{row.project_count}</DnaTableCell>
              </DnaTableRow>
            ))}
          </DnaTable>
        </Box>
      </Stack>

      <Stack spacing={1} data-testid="reports-trends">
        <Typography variant="h6">Weekly Trends</Typography>
        <TrendsChart trends={trends} />
      </Stack>

      {showManagerSections ? (
        <>
          <Stack spacing={1} data-testid="reports-team">
            <Typography variant="h6">Team Overview</Typography>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5}>
              <DnaTextField
                size="small"
                label="Search"
                value={teamSearch}
                onChange={(event) => setTeamSearch(event.target.value)}
                inputProps={{ "data-testid": "reports-team-search" }}
              />
              <DnaSelect
                inputLabel="Status"
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value as TeamStatusFilter)}
                data-testid="reports-team-status-filter"
              >
                <MenuItem value="all">All</MenuItem>
                <MenuItem value="submitted">Submitted</MenuItem>
                <MenuItem value="approved">Approved</MenuItem>
                <MenuItem value="missing">Missing</MenuItem>
              </DnaSelect>
            </Stack>
            <Box sx={{ overflowX: "auto" }}>
              <DnaTable columns={TEAM_COLUMNS} data-testid="reports-team-table">
                {shownTeamRows.map((row) => (
                  <DnaTableRow
                    key={normalizeTeamKey(row)}
                    data-testid={`reports-team-row-${row.user_id || row.email}`}
                  >
                    <DnaTableCell>
                      <Box component="span" title={row.full_name} sx={textCellSx}>
                        {row.full_name}
                      </Box>
                      <Box
                        component="div"
                        title={row.email}
                        sx={{ ...textCellSx, color: "text.secondary", fontSize: "0.75rem" }}
                      >
                        {row.email}
                      </Box>
                    </DnaTableCell>
                    <DnaTableCell>{toHours(row.logged_minutes)}</DnaTableCell>
                    <DnaTableCell>{row.utilization_pct.toFixed(2)}%</DnaTableCell>
                    <DnaTableCell>{row.submitted_weeks}</DnaTableCell>
                    <DnaTableCell>{row.approved_weeks}</DnaTableCell>
                    <DnaTableCell>{row.missing_weeks}</DnaTableCell>
                    <DnaTableCell>
                      <Box component="span" title={row.submission_status} sx={textCellSx}>
                        {row.submission_status}
                      </Box>
                    </DnaTableCell>
                  </DnaTableRow>
                ))}
              </DnaTable>
            </Box>
            {filteredSortedTeam.length > TEAM_LIMIT ? (
              <DnaButton
                size="small"
                variant="text"
                onClick={() => setTeamExpanded((current) => !current)}
                data-testid="reports-team-show-more"
                sx={{ alignSelf: "flex-start" }}
              >
                {teamExpanded ? "Show less" : "Show more"}
              </DnaButton>
            ) : null}
          </Stack>

          <Stack spacing={1} data-testid="reports-missing-timesheets">
            <Typography variant="h6">Missing Timesheets</Typography>
            <Box sx={{ overflowX: "auto" }}>
              <DnaTable columns={MISSING_COLUMNS} data-testid="reports-missing-table">
                {shownMissingRows.map((row) => (
                  <DnaTableRow
                    key={normalizeMissingKey(row)}
                    data-testid={`reports-missing-row-${row.user_id || row.email}`}
                  >
                    <DnaTableCell>
                      <Box component="span" title={row.full_name} sx={textCellSx}>
                        {row.full_name}
                      </Box>
                      <Box
                        component="div"
                        title={row.email}
                        sx={{ ...textCellSx, color: "text.secondary", fontSize: "0.75rem" }}
                      >
                        {row.email}
                      </Box>
                    </DnaTableCell>
                    <DnaTableCell>{row.missing_count}</DnaTableCell>
                    <DnaTableCell>
                      <Box
                        component="span"
                        title={row.missing_week_starts.join(", ")}
                        sx={{ ...textCellSx, maxWidth: 320 }}
                      >
                        {row.missing_week_starts.join(", ")}
                      </Box>
                    </DnaTableCell>
                  </DnaTableRow>
                ))}
              </DnaTable>
            </Box>
            {normalizedMissing.length > MISSING_LIMIT ? (
              <DnaButton
                size="small"
                variant="text"
                onClick={() => setMissingExpanded((current) => !current)}
                data-testid="reports-missing-show-more"
                sx={{ alignSelf: "flex-start" }}
              >
                {missingExpanded ? "Show less" : "Show more"}
              </DnaButton>
            ) : null}
          </Stack>
        </>
      ) : null}
    </Stack>
  );
}

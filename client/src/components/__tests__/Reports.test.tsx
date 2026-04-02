import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ThemeProvider } from "@mui/material/styles";
import { Reports } from "../Reports";
import { theme } from "../../design-system/tokens";

function renderWithTheme(ui: React.ReactElement) {
  return render(<ThemeProvider theme={theme}>{ui}</ThemeProvider>);
}

const baseProps = {
  personal: {
    scope: "self",
    user_count: 1,
    logged_minutes: 300,
    billable_minutes: 240,
    non_billable_minutes: 60,
    expected_minutes: 2400,
    utilization_pct: 12.5,
  },
  projects: [
    {
      project_id: 1,
      project_name: "Acme",
      client_id: 1,
      client_name: "Client A",
      total_minutes: 300,
      total_hours: 5,
      billable_minutes: 240,
      non_billable_minutes: 60,
    },
  ],
  clients: [
    {
      client_id: 1,
      client_name: "Client A",
      total_minutes: 300,
      total_hours: 5,
      project_count: 1,
    },
  ],
  trends: [
    {
      week_start: "2026-01-12",
      logged_minutes: 120,
      billable_minutes: 120,
      non_billable_minutes: 0,
      expected_minutes: 2400,
      utilization_pct: 5,
    },
    {
      week_start: "2026-01-19",
      logged_minutes: 180,
      billable_minutes: 120,
      non_billable_minutes: 60,
      expected_minutes: 2400,
      utilization_pct: 7.5,
    },
  ],
  team: [
    {
      user_id: 8,
      full_name: "Team Member",
      email: "team@dna.example.com",
      logged_minutes: 300,
      expected_minutes: 2400,
      utilization_pct: 12.5,
      submitted_weeks: 1,
      approved_weeks: 0,
      missing_weeks: 1,
      submission_status: "missing",
    },
  ],
  missingTimesheets: [
    {
      user_id: 8,
      full_name: "Team Member",
      email: "team@dna.example.com",
      missing_count: 1,
      missing_week_starts: ["2026-01-19"],
    },
  ],
  isLoading: false,
};

describe("Reports", () => {
  it("renders analytics sections and trends chart", () => {
    renderWithTheme(<Reports {...baseProps} showManagerSections={false} />);

    expect(screen.getByTestId("reports-personal")).toBeInTheDocument();
    expect(screen.getByTestId("reports-projects-table")).toBeInTheDocument();
    expect(screen.getByTestId("reports-clients-table")).toBeInTheDocument();
    expect(screen.getByTestId("reports-trends-chart")).toBeInTheDocument();
    expect(screen.queryByTestId("reports-team")).not.toBeInTheDocument();
  });

  it("shows manager-only sections when enabled", () => {
    renderWithTheme(<Reports {...baseProps} showManagerSections />);

    expect(screen.getByTestId("reports-team-table")).toBeInTheDocument();
    expect(screen.getByTestId("reports-missing-table")).toBeInTheDocument();
  });

  it("limits team/missing rows by default and supports show more/less", async () => {
    const user = userEvent.setup();
    const teamRows = Array.from({ length: 12 }, (_, index) => ({
      user_id: index + 1,
      full_name: `Team ${index + 1}`,
      email: `team${index + 1}@dna.example.com`,
      logged_minutes: 1200 - index * 10,
      expected_minutes: 2400,
      utilization_pct: 40,
      submitted_weeks: 1,
      approved_weeks: 0,
      missing_weeks: 1,
      submission_status: index % 2 === 0 ? "submitted" : "missing",
    }));
    const missingRows = Array.from({ length: 12 }, (_, index) => ({
      user_id: index + 1,
      full_name: `Missing ${index + 1}`,
      email: `missing${index + 1}@dna.example.com`,
      missing_count: 1,
      missing_week_starts: ["2026-01-19"],
    }));

    renderWithTheme(
      <Reports
        {...baseProps}
        team={teamRows}
        missingTimesheets={missingRows}
        showManagerSections
      />,
    );

    expect(screen.getAllByTestId(/reports-team-row-/)).toHaveLength(10);
    expect(screen.getAllByTestId(/reports-missing-row-/)).toHaveLength(10);

    await user.click(screen.getByTestId("reports-team-show-more"));
    await user.click(screen.getByTestId("reports-missing-show-more"));

    expect(screen.getAllByTestId(/reports-team-row-/)).toHaveLength(12);
    expect(screen.getAllByTestId(/reports-missing-row-/)).toHaveLength(12);
    expect(screen.getByTestId("reports-team-show-more")).toHaveTextContent("Show less");
    expect(screen.getByTestId("reports-missing-show-more")).toHaveTextContent("Show less");
  });

  it("de-duplicates and filters team rows", async () => {
    const user = userEvent.setup();
    renderWithTheme(
      <Reports
        {...baseProps}
        team={[
          {
            user_id: 1,
            full_name: "Alex Johnson",
            email: "alex@dna.example.com",
            logged_minutes: 300,
            expected_minutes: 2400,
            utilization_pct: 12.5,
            submitted_weeks: 1,
            approved_weeks: 0,
            missing_weeks: 1,
            submission_status: "missing",
          },
          {
            user_id: 1,
            full_name: "Alex Johnson",
            email: "alex@dna.example.com",
            logged_minutes: 100,
            expected_minutes: 2400,
            utilization_pct: 4.2,
            submitted_weeks: 1,
            approved_weeks: 0,
            missing_weeks: 1,
            submission_status: "submitted",
          },
        ]}
        showManagerSections
      />,
    );

    expect(screen.getAllByTestId(/reports-team-row-/)).toHaveLength(1);

    await user.type(screen.getByTestId("reports-team-search"), "alex");
    expect(screen.getAllByTestId(/reports-team-row-/)).toHaveLength(1);

    await user.click(screen.getByRole("combobox", { name: "Status" }));
    await user.click(await screen.findByRole("option", { name: "Submitted" }));
    expect(screen.queryAllByTestId(/reports-team-row-/)).toHaveLength(0);
  });
});

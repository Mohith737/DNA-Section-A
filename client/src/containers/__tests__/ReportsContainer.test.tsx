import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ThemeProvider } from "@mui/material/styles";
import { ReportsContainer } from "../ReportsContainer";
import { theme } from "../../design-system/tokens";

const useAuthMock = vi.fn();
const useReportPersonalMock = vi.fn();
const useReportProjectsMock = vi.fn();
const useReportClientsMock = vi.fn();
const useReportTrendsMock = vi.fn();
const useReportTeamMock = vi.fn();
const useReportMissingMock = vi.fn();
const useUsersMock = vi.fn();
const useTeamUsersMock = vi.fn();
const useProjectsMock = vi.fn();
const useClientsMock = vi.fn();

vi.mock("../../lib/auth", () => ({
  useAuth: () => useAuthMock(),
}));

vi.mock("../../data", () => ({
  useReportPersonal: (args: unknown) => useReportPersonalMock(args),
  useReportProjects: (args: unknown) => useReportProjectsMock(args),
  useReportClients: (args: unknown) => useReportClientsMock(args),
  useReportTrends: (args: unknown) => useReportTrendsMock(args),
  useReportTeam: (args: unknown) => useReportTeamMock(args),
  useReportMissingTimesheets: (args: unknown) => useReportMissingMock(args),
  useUsers: (enabled: boolean) => useUsersMock(enabled),
  useTeamUsers: (enabled: boolean) => useTeamUsersMock(enabled),
  useProjects: () => useProjectsMock(),
  useClients: () => useClientsMock(),
}));

function renderWithTheme(ui: React.ReactElement) {
  return render(<ThemeProvider theme={theme}>{ui}</ThemeProvider>);
}

function setupDefaultMocks() {
  useAuthMock.mockReturnValue({
    data: { id: 1, role: "employee", email: "e@d.com", full_name: "Emp" },
  });
  useUsersMock.mockReturnValue({ data: [] });
  useTeamUsersMock.mockReturnValue({ data: [] });
  useProjectsMock.mockReturnValue({ data: [] });
  useClientsMock.mockReturnValue({ data: [] });
  useReportPersonalMock.mockReturnValue({ data: null, isLoading: false, isError: false });
  useReportProjectsMock.mockReturnValue({ data: [], isLoading: false, isError: false });
  useReportClientsMock.mockReturnValue({ data: [], isLoading: false, isError: false });
  useReportTrendsMock.mockReturnValue({ data: [], isLoading: false, isError: false });
  useReportTeamMock.mockReturnValue({ data: [], isLoading: false, isError: false });
  useReportMissingMock.mockReturnValue({ data: [], isLoading: false, isError: false });
}

describe("ReportsContainer", () => {
  it("renders filters and analytics section", () => {
    setupDefaultMocks();
    renderWithTheme(<ReportsContainer />);

    expect(screen.getByTestId("reports-filters")).toBeInTheDocument();
    expect(screen.getByTestId("reports-analytics")).toBeInTheDocument();
  });

  it("updates query args when custom date changes", async () => {
    setupDefaultMocks();
    const user = userEvent.setup();
    renderWithTheme(<ReportsContainer />);

    await user.clear(screen.getByTestId("reports-from"));
    await user.type(screen.getByTestId("reports-from"), "2026-01-01");

    const lastCall = useReportPersonalMock.mock.calls.at(-1)?.[0] as { fromDate: string };
    expect(lastCall.fromDate).toBe("2026-01-01");
  });
});

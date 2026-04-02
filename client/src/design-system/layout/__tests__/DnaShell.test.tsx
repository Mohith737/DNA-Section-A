import { ThemeProvider } from "@mui/material/styles";
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { theme } from "../../tokens";
import { DnaShell } from "../DnaShell";
import type { User } from "../../../lib/api";

function renderShell(user: User) {
  return render(
    <ThemeProvider theme={theme}>
      <MemoryRouter initialEntries={["/"]}>
        <Routes>
          <Route path="/" element={<DnaShell user={user} />}>
            <Route index element={<div>Home</div>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </ThemeProvider>,
  );
}

const baseUser = {
  id: 1,
  email: "user@dna.example.com",
  full_name: "User",
  role: "employee",
} as const;

describe("DnaShell navigation", () => {
  it("shows admin navigation", () => {
    renderShell({ ...baseUser, role: "admin" });

    expect(screen.getByTestId("nav-timesheet")).toBeInTheDocument();
    expect(screen.getByTestId("nav-admin-home")).toBeInTheDocument();
    expect(screen.getByTestId("nav-reports")).toBeInTheDocument();
    expect(screen.getByTestId("nav-admin-clients")).toBeInTheDocument();
    expect(screen.getByTestId("nav-admin-projects")).toBeInTheDocument();
    expect(screen.getByTestId("nav-admin-users")).toBeInTheDocument();
    expect(screen.getByTestId("nav-manager-home")).toBeInTheDocument();
    expect(screen.getByTestId("nav-manager-approvals")).toBeInTheDocument();
    expect(screen.getByTestId("nav-manager-reports")).toBeInTheDocument();
    expect(screen.getByTestId("nav-manager-clients")).toBeInTheDocument();
    expect(screen.getByTestId("nav-manager-team")).toBeInTheDocument();
    expect(screen.getByTestId("nav-hr-approvals")).toBeInTheDocument();
  });

  it("shows manager navigation", () => {
    renderShell({ ...baseUser, role: "manager" });

    expect(screen.getByTestId("nav-timesheet")).toBeInTheDocument();
    expect(screen.getByTestId("nav-manager-home")).toBeInTheDocument();
    expect(screen.getByTestId("nav-manager-approvals")).toBeInTheDocument();
    expect(screen.getByTestId("nav-manager-reports")).toBeInTheDocument();
    expect(screen.getByTestId("nav-manager-clients")).toBeInTheDocument();
    expect(screen.getByTestId("nav-manager-team")).toBeInTheDocument();
    expect(screen.getByTestId("nav-reports")).toBeInTheDocument();
    expect(screen.queryByTestId("nav-admin-clients")).not.toBeInTheDocument();
    expect(screen.queryByTestId("nav-admin-users")).not.toBeInTheDocument();
  });

  it("shows HR navigation", () => {
    renderShell({ ...baseUser, role: "hr" });

    expect(screen.getByTestId("nav-timesheet")).toBeInTheDocument();
    expect(screen.getByTestId("nav-reports")).toBeInTheDocument();
    expect(screen.getByTestId("nav-hr-approvals")).toBeInTheDocument();
    expect(screen.queryByTestId("nav-manager-approvals")).not.toBeInTheDocument();
    expect(screen.queryByTestId("nav-admin-clients")).not.toBeInTheDocument();
  });
});

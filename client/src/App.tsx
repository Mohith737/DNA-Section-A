import { Suspense } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import Box from "@mui/material/Box";
import CircularProgress from "@mui/material/CircularProgress";
import Typography from "@mui/material/Typography";
import { useAuth } from "./lib/auth";
import { DnaShell } from "./design-system";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { LoginPage } from "./pages/LoginPage";
import { LogoutPage } from "./pages/LogoutPage";
import { TimesheetPage } from "./pages/TimesheetPage";
import { HolidaysPage } from "./pages/HolidaysPage";
import { ClientsPage } from "./pages/ClientsPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { AdminDashboardPage } from "./pages/AdminDashboardPage";
import { ReportsPage } from "./pages/ReportsPage";
import { UserManagementPage } from "./pages/UserManagementPage";
import { ShowcasePage } from "./pages/ShowcasePage";
import { SitemapPage } from "./pages/SitemapPage";
import { ManagerDashboardPage } from "./pages/ManagerDashboardPage";
import { ManagerApprovalsPage } from "./pages/ManagerApprovalsPage";
import { ManagerReportsPage } from "./pages/ManagerReportsPage";
import { ManagerClientsPage } from "./pages/ManagerClientsPage";
import { ManagerTeamPage } from "./pages/ManagerTeamPage";
import { HrApprovalsPage } from "./pages/HrApprovalsPage";

function LoadingFallback() {
  return (
    <Box
      sx={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        gap: 1.5,
      }}
    >
      <CircularProgress size={20} />
      <Typography variant="body2" color="text.secondary">
        Loading…
      </Typography>
    </Box>
  );
}

function ProtectedLayout() {
  const location = useLocation();
  const { data: user, isLoading } = useAuth();

  if (isLoading) {
    return (
      <Box
        sx={{
          minHeight: "100vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: 1.5,
        }}
      >
        <CircularProgress size={20} />
        <Typography variant="body2" color="text.secondary">
          Checking your session…
        </Typography>
      </Box>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  return <DnaShell user={user} />;
}

function NotFound() {
  return (
    <Box
      sx={{
        minHeight: "50vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      <Typography variant="body2" color="text.secondary">
        Page not found.
      </Typography>
    </Box>
  );
}

function ApprovalsRedirect() {
  const { data: user, isLoading } = useAuth();
  if (isLoading) {
    return <LoadingFallback />;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (user.role === "manager") {
    return <Navigate to="/manager/approvals" replace />;
  }
  if (user.role === "hr" || user.role === "admin") {
    return <Navigate to="/hr/approvals" replace />;
  }
  return <Navigate to="/" replace />;
}

function App() {
  return (
    <ErrorBoundary>
      <Suspense fallback={<LoadingFallback />}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/logout" element={<LogoutPage />} />
          <Route element={<ProtectedLayout />}>
            <Route path="/" element={<TimesheetPage />} />
            <Route path="/holidays" element={<HolidaysPage />} />
            <Route element={<ProtectedRoute roles={["admin"]} />}>
              <Route path="/admin" element={<AdminDashboardPage />} />
              <Route path="/admin/clients" element={<ClientsPage />} />
              <Route path="/admin/projects" element={<ProjectsPage />} />
              <Route path="/admin/users" element={<UserManagementPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={["manager", "admin"]} />}>
              <Route path="/manager" element={<ManagerDashboardPage />} />
              <Route path="/manager/approvals" element={<ManagerApprovalsPage />} />
              <Route path="/manager/reports" element={<ManagerReportsPage />} />
              <Route path="/manager/clients" element={<ManagerClientsPage />} />
              <Route path="/manager/team" element={<ManagerTeamPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={["hr", "admin"]} />}>
              <Route path="/hr/approvals" element={<HrApprovalsPage />} />
            </Route>
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/approvals" element={<ApprovalsRedirect />} />
            <Route path="/showcase" element={<ShowcasePage />} />
            <Route path="/sitemap" element={<SitemapPage />} />
          </Route>
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
    </ErrorBoundary>
  );
}

export default App;

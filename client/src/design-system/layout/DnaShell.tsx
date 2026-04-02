import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Stack from "@mui/material/Stack";
import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import { Link, NavLink, Outlet } from "react-router-dom";
import type { User } from "../../lib/api";
import {
  canManageClientsProjects,
  canManageUsers,
  canViewHrNav,
  canViewManagerNav,
  canViewReports,
} from "../../lib/rbac";

type DnaShellProps = {
  user: User;
};

const navItems = (user: User) => {
  const items = [{ to: "/", label: "Timesheet", testId: "nav-timesheet" }];

  items.push({ to: "/holidays", label: "Holidays", testId: "nav-holidays" });

  if (canViewReports(user)) {
    items.push({ to: "/reports", label: "Reports", testId: "nav-reports" });
  }

  if (canViewManagerNav(user)) {
    items.push({ to: "/manager", label: "Manager", testId: "nav-manager-home" });
    items.push({
      to: "/manager/approvals",
      label: "Mgr Approvals",
      testId: "nav-manager-approvals",
    });
    items.push({
      to: "/manager/reports",
      label: "Mgr Reports",
      testId: "nav-manager-reports",
    });
    items.push({
      to: "/manager/clients",
      label: "Mgr Clients",
      testId: "nav-manager-clients",
    });
    items.push({
      to: "/manager/team",
      label: "My Team",
      testId: "nav-manager-team",
    });
  }

  if (canViewHrNav(user)) {
    items.push({ to: "/hr/approvals", label: "HR Approvals", testId: "nav-hr-approvals" });
  }

  if (canManageUsers(user)) {
    items.push({ to: "/admin", label: "Admin", testId: "nav-admin-home" });
  }

  if (canManageClientsProjects(user)) {
    items.push({ to: "/admin/clients", label: "Clients", testId: "nav-admin-clients" });
    items.push({ to: "/admin/projects", label: "Projects", testId: "nav-admin-projects" });
  }

  if (canManageUsers(user)) {
    items.push({ to: "/admin/users", label: "Users", testId: "nav-admin-users" });
  }

  return items;
};

/**
 * DnaShell – application shell layout.
 *
 * Renders the AppBar with navigation, user info, and an `<Outlet />`
 * for the active page content. Replaces the old Layout.tsx component.
 */
export function DnaShell({ user }: DnaShellProps) {
  return (
    <Box sx={{ minHeight: "100vh" }}>
      <AppBar position="sticky">
        <Toolbar
          sx={{
            maxWidth: 1152,
            width: "100%",
            mx: "auto",
            px: { xs: 2, sm: 3 },
            gap: 2,
            flexWrap: "wrap",
          }}
        >
          <Typography
            variant="h6"
            component={Link}
            to="/"
            sx={{
              textDecoration: "none",
              color: "text.primary",
              fontWeight: 700,
            }}
            data-testid="brand-logo"
          >
            DNA
          </Typography>

          <Stack direction="row" spacing={0.5} sx={{ flexGrow: 1 }}>
            {navItems(user).map((item) => (
              <Button
                key={item.to}
                component={NavLink}
                to={item.to}
                end={item.to === "/"}
                size="small"
                data-testid={item.testId}
                sx={{
                  color: "text.secondary",
                  "&.active": {
                    bgcolor: "secondary.main",
                    color: "secondary.contrastText",
                    "&:hover": { bgcolor: "secondary.dark" },
                  },
                }}
              >
                {item.label}
              </Button>
            ))}
          </Stack>

          <Stack
            direction="row"
            spacing={1.5}
            alignItems="center"
            data-testid="auth-status"
          >
            <Box sx={{ textAlign: "right" }}>
              <Typography
                variant="body2"
                fontWeight={600}
                color="text.primary"
                data-testid="auth-user-name"
              >
                {user.full_name}
              </Typography>
              <Typography
                variant="caption"
                color="text.secondary"
                data-testid="auth-user-email"
              >
                {user.email}
              </Typography>
            </Box>
            <Button
              component={Link}
              to="/logout"
              variant="outlined"
              size="small"
              color="inherit"
              data-testid="nav-logout"
              sx={{ color: "text.secondary", borderColor: "divider" }}
            >
              Log out
            </Button>
          </Stack>
        </Toolbar>
      </AppBar>

      <Box
        component="main"
        sx={{ maxWidth: 1152, mx: "auto", px: { xs: 2, sm: 3 }, py: 4 }}
      >
        <Outlet />
      </Box>
    </Box>
  );
}

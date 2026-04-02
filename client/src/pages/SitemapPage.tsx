import { Link } from "react-router-dom";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { DnaPageHeader, DnaSection } from "../design-system";

const routes = [
  { path: "/", label: "Timesheet", description: "Log and manage weekly time entries" },
  { path: "/holidays", label: "Holidays", description: "View company holidays" },
  { path: "/manager", label: "Manager", description: "Manager dashboard" },
  { path: "/manager/approvals", label: "Manager Approvals", description: "Approve team timesheets" },
  { path: "/manager/reports", label: "Manager Reports", description: "Team timesheet summary" },
  { path: "/manager/clients", label: "Manager Clients", description: "View clients list" },
  { path: "/manager/team", label: "Manager Team", description: "Direct report roster" },
  { path: "/hr/approvals", label: "HR Approvals", description: "Final HR approvals" },
  { path: "/reports", label: "Reports", description: "Organization timesheet summary" },
  { path: "/admin/clients", label: "Clients", description: "Manage client records" },
  { path: "/admin/projects", label: "Projects", description: "Manage project records" },
  { path: "/admin/users", label: "Users", description: "Manage users and roles" },
  { path: "/login", label: "Login", description: "Authentication page" },
  { path: "/logout", label: "Logout", description: "Sign out and clear session" },
  { path: "/showcase", label: "Showcase", description: "Design system component gallery" },
  { path: "/sitemap", label: "Sitemap", description: "This page — all application routes" },
];

/**
 * SitemapPage – project harness listing all application routes.
 *
 * Helps developers and testers quickly navigate to any page.
 */
export function SitemapPage() {
  return (
    <>
      <DnaPageHeader
        title="Sitemap"
        subtitle="All application routes at a glance"
      />
      <DnaSection title="Routes">
        <Stack spacing={1.5}>
          {routes.map((route) => (
            <Stack
              key={route.path}
              direction="row"
              spacing={2}
              alignItems="baseline"
            >
              <Typography
                component={Link}
                to={route.path}
                variant="body2"
                fontWeight={600}
                color="primary"
                sx={{ textDecoration: "none", minWidth: 160 }}
              >
                {route.path}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                {route.label} — {route.description}
              </Typography>
            </Stack>
          ))}
        </Stack>
      </DnaSection>
    </>
  );
}

import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { Link } from "react-router-dom";
import { DnaCard, DnaButton } from "../design-system";

const LINKS = [
  { to: "/admin/users", label: "User Management" },
  { to: "/admin/clients", label: "Clients" },
  { to: "/admin/projects", label: "Projects" },
  { to: "/hr/approvals", label: "Approvals" },
  { to: "/reports", label: "Reports" },
];

export function AdminDashboard() {
  return (
    <Stack spacing={3}>
      <DnaCard>
        <Typography variant="h6" gutterBottom>
          Admin Tools
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Manage users, projects, approvals, and reports from here.
        </Typography>
      </DnaCard>

      <DnaCard>
        <Typography variant="subtitle1" gutterBottom>
          Quick Links
        </Typography>
        <Stack direction={{ xs: "column", sm: "row" }} spacing={2} flexWrap="wrap">
          {LINKS.map((link) => (
            <DnaButton<typeof Link>
              key={link.to}
              component={Link}
              to={link.to}
              size="small"
            >
              {link.label}
            </DnaButton>
          ))}
        </Stack>
      </DnaCard>
    </Stack>
  );
}

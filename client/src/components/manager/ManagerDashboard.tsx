import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useNavigate } from "react-router-dom";
import { DnaButton, DnaCard } from "../../design-system";

const LINKS = [
  { to: "/manager/approvals", label: "Approvals" },
  { to: "/manager/reports", label: "Reports" },
  { to: "/manager/clients", label: "Clients" },
  { to: "/manager/team", label: "My Team" },
];

export function ManagerDashboard() {
  const navigate = useNavigate();

  return (
    <Stack spacing={3}>
      <DnaCard>
        <Typography variant="h6" gutterBottom>
          Manager Dashboard
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Review timesheets, track your team's reports, and keep tabs on clients.
        </Typography>
      </DnaCard>

      <DnaCard>
        <Typography variant="subtitle1" gutterBottom>
          Quick Links
        </Typography>
        <Stack direction={{ xs: "column", sm: "row" }} spacing={2} flexWrap="wrap">
          {LINKS.map((link) => (
            <DnaButton key={link.to} size="small" onClick={() => navigate(link.to)}>
              {link.label}
            </DnaButton>
          ))}
        </Stack>
      </DnaCard>
    </Stack>
  );
}

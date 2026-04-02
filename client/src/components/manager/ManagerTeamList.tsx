import Typography from "@mui/material/Typography";
import {
  DnaSection,
  DnaTable,
  DnaTableCell,
  DnaTableRow,
  DnaStatusBadge,
} from "../../design-system";
import type { UserRow } from "../../lib/api";

const COLUMNS = [
  { key: "name", label: "Name" },
  { key: "email", label: "Email" },
  { key: "role", label: "Role", width: 140 },
  { key: "status", label: "Status", width: 120 },
];

type ManagerTeamListProps = {
  users: UserRow[];
  isLoading: boolean;
};

export function ManagerTeamList({ users, isLoading }: ManagerTeamListProps) {
  return (
    <DnaSection title="My Team" data-testid="manager-team">
      {isLoading ? (
        <Typography variant="body2" color="text.secondary">
          Loading team…
        </Typography>
      ) : users.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          No direct reports found.
        </Typography>
      ) : (
        <DnaTable columns={COLUMNS} data-testid="manager-team-table">
          {users.map((user) => (
            <DnaTableRow key={user.id} data-testid={`manager-team-row-${user.id}`}>
              <DnaTableCell>{user.full_name}</DnaTableCell>
              <DnaTableCell>{user.email}</DnaTableCell>
              <DnaTableCell>{user.role}</DnaTableCell>
              <DnaTableCell>
                <DnaStatusBadge status={user.is_active ? "active" : "inactive"} />
              </DnaTableCell>
            </DnaTableRow>
          ))}
        </DnaTable>
      )}
    </DnaSection>
  );
}

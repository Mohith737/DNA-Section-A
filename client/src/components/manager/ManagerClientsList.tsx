import Typography from "@mui/material/Typography";
import {
  DnaSection,
  DnaTable,
  DnaTableCell,
  DnaTableRow,
  DnaStatusBadge,
} from "../../design-system";
import type { Client } from "../../lib/api";

const COLUMNS = [
  { key: "name", label: "Name" },
  { key: "status", label: "Status", width: 120 },
];

type ManagerClientsListProps = {
  clients: Client[];
  isLoading: boolean;
};

export function ManagerClientsList({ clients, isLoading }: ManagerClientsListProps) {
  return (
    <DnaSection title="Clients" data-testid="manager-clients">
      {isLoading ? (
        <Typography variant="body2" color="text.secondary">
          Loading clients…
        </Typography>
      ) : clients.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          No clients found.
        </Typography>
      ) : (
        <DnaTable columns={COLUMNS} data-testid="manager-clients-table">
          {clients.map((client) => (
            <DnaTableRow key={client.id} data-testid={`manager-client-row-${client.id}`}>
              <DnaTableCell>{client.name}</DnaTableCell>
              <DnaTableCell>
                <DnaStatusBadge status={client.is_active ? "active" : "inactive"} />
              </DnaTableCell>
            </DnaTableRow>
          ))}
        </DnaTable>
      )}
    </DnaSection>
  );
}

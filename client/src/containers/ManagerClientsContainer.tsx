import Box from "@mui/material/Box";
import { useClients } from "../data";
import { ManagerClientsList } from "../components/manager/ManagerClientsList";

export function ManagerClientsContainer() {
  const { data: clients = [], isLoading } = useClients();

  return (
    <Box sx={{ display: "flex", flexDirection: "column", gap: 3 }}>
      <ManagerClientsList clients={clients} isLoading={isLoading} />
    </Box>
  );
}

import Box from "@mui/material/Box";
import { useTeamUsers } from "../data";
import { ManagerTeamList } from "../components/manager/ManagerTeamList";

export function ManagerTeamContainer() {
  const { data: users = [], isLoading } = useTeamUsers();

  return (
    <Box sx={{ display: "flex", flexDirection: "column", gap: 3 }}>
      <ManagerTeamList users={users} isLoading={isLoading} />
    </Box>
  );
}

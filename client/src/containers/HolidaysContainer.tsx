import Box from "@mui/material/Box";
import { useMemo } from "react";
import { useHolidays } from "../data";
import { useCreateHoliday, useDeleteHoliday, useUpdateHoliday } from "../data/mutations";
import { HolidayList } from "../components/holidays";
import { useAuth } from "../lib/auth";
import { canManageHolidays } from "../lib/rbac";

/**
 * HolidaysContainer – wires holiday data to UI components.
 */
export function HolidaysContainer() {
  const { data: holidays = [], isLoading } = useHolidays();
  const { data: user } = useAuth();
  const isAdmin = canManageHolidays(user);
  const createHoliday = useCreateHoliday();
  const updateHoliday = useUpdateHoliday();
  const deleteHoliday = useDeleteHoliday();

  const { upcoming, past } = useMemo(() => {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const upcomingList = [];
    const pastList = [];
    for (const holiday of holidays) {
      const holidayDate = new Date(holiday.date);
      holidayDate.setHours(0, 0, 0, 0);
      if (holidayDate >= today) {
        upcomingList.push(holiday);
      } else {
        pastList.push(holiday);
      }
    }
    return { upcoming: upcomingList, past: pastList };
  }, [holidays]);

  const isBusy =
    createHoliday.isPending || updateHoliday.isPending || deleteHoliday.isPending;

  return (
    <Box
      sx={{ display: "flex", flexDirection: "column", gap: 3 }}
      data-testid="holidays-page"
    >
      {isLoading ? (
        <Box>Loading\u2026</Box>
      ) : (
        <HolidayList
          upcoming={upcoming}
          past={past}
          isAdmin={isAdmin}
          isBusy={isBusy}
          onCreate={(payload) => createHoliday.mutateAsync(payload)}
          onUpdate={(payload) => updateHoliday.mutateAsync(payload)}
          onDelete={(holidayId) => deleteHoliday.mutateAsync(holidayId)}
        />
      )}
    </Box>
  );
}

import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { DnaButton } from "../../design-system";

type TimesheetWeekNavigatorProps = {
  weekLabel: string;
  isCurrentWeek: boolean;
  onPrevWeek: () => void;
  onNextWeek: () => void;
  onCurrentWeek: () => void;
};

/**
 * TimesheetWeekNavigator – previous/next/current controls for week navigation.
 */
export function TimesheetWeekNavigator({
  weekLabel,
  isCurrentWeek,
  onPrevWeek,
  onNextWeek,
  onCurrentWeek,
}: TimesheetWeekNavigatorProps) {
  return (
    <Stack
      direction={{ xs: "column", sm: "row" }}
      spacing={2}
      alignItems={{ xs: "flex-start", sm: "center" }}
      justifyContent="space-between"
    >
      <Typography variant="h6" data-testid="timesheet-week-label">
        {weekLabel}
      </Typography>
      <Stack direction="row" spacing={1}>
        <DnaButton size="small" variant="outlined" onClick={onPrevWeek} data-testid="timesheet-week-prev">
          Previous week
        </DnaButton>
        <DnaButton size="small" variant="outlined" onClick={onNextWeek} data-testid="timesheet-week-next">
          Next week
        </DnaButton>
        {!isCurrentWeek ? (
          <DnaButton size="small" onClick={onCurrentWeek} data-testid="timesheet-week-current">
            Current week
          </DnaButton>
        ) : null}
      </Stack>
    </Stack>
  );
}

import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import Stack from "@mui/material/Stack";
import { DnaButton, DnaStatusBadge, DnaCard, DnaChip } from "../../design-system";
import { TimesheetWeekNavigator } from "./TimesheetWeekNavigator";

type WeekDay = {
  date: string;
  label: string;
  isHoliday: boolean;
  holidayName?: string;
};

type TimesheetWeekHeaderProps = {
  weekLabel: string;
  status: string;
  totalMinutes: number;
  isSubmitting: boolean;
  onSubmit: () => void;
  weekDays: WeekDay[];
  isCurrentWeek: boolean;
  onPrevWeek: () => void;
  onNextWeek: () => void;
  onCurrentWeek: () => void;
};

/**
 * Displays the current week summary: date range, status badge,
 * total minutes, and the "Submit week" button.
 */
export function TimesheetWeekHeader({
  weekLabel,
  status,
  totalMinutes,
  isSubmitting,
  onSubmit,
  weekDays,
  isCurrentWeek,
  onPrevWeek,
  onNextWeek,
  onCurrentWeek,
}: TimesheetWeekHeaderProps) {
  const isSubmitted = ["submitted", "manager_approved", "hr_approved", "approved"].includes(
    status,
  );

  return (
    <DnaCard data-testid="timesheet-week-header">
      <TimesheetWeekNavigator
        weekLabel={weekLabel}
        isCurrentWeek={isCurrentWeek}
        onPrevWeek={onPrevWeek}
        onNextWeek={onNextWeek}
        onCurrentWeek={onCurrentWeek}
      />

      <Box
        sx={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 2,
          mt: 2,
        }}
      >
        <Box>
          <Typography variant="subtitle1">
            {isCurrentWeek ? "This Week" : "Selected Week"}
          </Typography>
          {isSubmitted ? (
            <Typography variant="body2" color="text.secondary">
              Submitted weeks are read-only.
            </Typography>
          ) : null}
        </Box>

        <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
          <DnaStatusBadge status={status} data-testid="timesheet-status" />
          <DnaButton
            size="small"
            onClick={onSubmit}
            disabled={isSubmitted || isSubmitting}
            data-testid="timesheet-submit-week"
          >
            {isSubmitting ? "Submitting\u2026" : "Submit week"}
          </DnaButton>
        </Box>
      </Box>

      <Typography
        variant="body2"
        color="text.secondary"
        sx={{ mt: 1.5 }}
        data-testid="timesheet-summary"
      >
        Total: {totalMinutes} minutes
      </Typography>

      <Stack
        direction="row"
        spacing={1}
        sx={{ mt: 2, flexWrap: "wrap" }}
        data-testid="timesheet-week-days"
      >
        {weekDays.map((day) => (
          <DnaChip
            key={day.date}
            label={day.label}
            color={day.isHoliday ? "secondary" : "default"}
            title={day.holidayName}
          />
        ))}
      </Stack>
    </DnaCard>
  );
}

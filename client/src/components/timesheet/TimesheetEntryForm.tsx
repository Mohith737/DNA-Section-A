import Box from "@mui/material/Box";
import MenuItem from "@mui/material/MenuItem";
import { type FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Typography from "@mui/material/Typography";
import {
  DnaButton,
  DnaTextField,
  DnaSelect,
  DnaSection,
  DnaFormField,
} from "../../design-system";
import type { Activity, Project } from "../../lib/api";

type TimesheetEntryFormProps = {
  projects: Project[];
  activities: Activity[];
  weekStart: string;
  weekEnd: string;
  isDisabled: boolean;
  isSubmitting: boolean;
  onSubmit: (payload: {
    project_id?: number;
    activity_id?: number;
    work_date: string;
    minutes: number;
    description?: string;
  }) => void;
};

/**
 * Form for creating a new timesheet entry.
 * Stateless — all state managed locally for form UX,
 * actual submission delegated to `onSubmit` callback.
 */
export function TimesheetEntryForm({
  projects,
  activities,
  weekStart,
  weekEnd,
  isDisabled,
  isSubmitting,
  onSubmit,
}: TimesheetEntryFormProps) {
  const hasProjects = projects.length > 0;
  const hasActivities = activities.length > 0;
  const [projectId, setProjectId] = useState<number | "">("");
  const [activityId, setActivityId] = useState<number | "">("");
  const [workType, setWorkType] = useState<"project" | "activity">(
    hasProjects ? "project" : "activity",
  );
  const [workDate, setWorkDate] = useState(weekStart);
  const [minutes, setMinutes] = useState("60");
  const [description, setDescription] = useState("");

  const defaultProjectId = hasProjects ? projects[0].id : "";
  const defaultActivityId = hasActivities ? activities[0].id : "";
  const effectiveProjectId = projectId === "" ? defaultProjectId : projectId;
  const effectiveActivityId = activityId === "" ? defaultActivityId : activityId;
  const hasValidTarget =
    (workType === "project" && effectiveProjectId !== "") ||
    (workType === "activity" && effectiveActivityId !== "");

  useEffect(() => {
    if (workType === "project" && !hasProjects && hasActivities) {
      setWorkType("activity");
    }
    if (workType === "activity" && !hasActivities && hasProjects) {
      setWorkType("project");
    }
  }, [workType, hasProjects, hasActivities]);

  useEffect(() => {
    setWorkDate(weekStart);
  }, [weekStart]);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!hasValidTarget || isDisabled) return;
    const targetPayload =
      workType === "project"
        ? { project_id: effectiveProjectId as number }
        : { activity_id: effectiveActivityId as number };
    onSubmit({
      ...targetPayload,
      work_date: workDate,
      minutes: Number(minutes),
      description: description.length > 0 ? description : undefined,
    });
    setDescription("");
    setMinutes("60");
  };

  return (
    <DnaSection
      title="Log time"
      actions={
        !hasProjects && workType === "project" ? (
          <Typography
            component={Link}
            to="/admin/projects"
            variant="body2"
            color="primary"
            sx={{ textDecoration: "none" }}
          >
            Add a project first
          </Typography>
        ) : !hasActivities && workType === "activity" ? (
          <Typography variant="body2" color="text.secondary">
            No activities configured
          </Typography>
        ) : undefined
      }
    >
      <Box
        component="form"
        onSubmit={handleSubmit}
        data-testid="timesheet-entry-form"
        sx={{
          display: "grid",
          gridTemplateColumns: { xs: "1fr", md: "1fr 1fr 1fr 1fr" },
          gap: 2,
        }}
      >
        <DnaFormField label="Work type">
          <DnaSelect
            value={workType}
            onChange={(e) => setWorkType(e.target.value as "project" | "activity")}
            disabled={isDisabled}
            data-testid="timesheet-entry-work-type"
          >
            <MenuItem value="project">Project</MenuItem>
            <MenuItem value="activity">Activity</MenuItem>
          </DnaSelect>
        </DnaFormField>

        <DnaFormField label={workType === "project" ? "Project" : "Activity"}>
          <DnaSelect
            value={workType === "project" ? effectiveProjectId : effectiveActivityId}
            onChange={(e) => {
              const value = e.target.value as number;
              if (workType === "project") {
                setProjectId(value);
              } else {
                setActivityId(value);
              }
            }}
            disabled={
              (workType === "project" ? !hasProjects : !hasActivities) || isDisabled
            }
            data-testid="timesheet-entry-work-item"
          >
            {workType === "project" ? (
              hasProjects ? (
                projects.map((p) => (
                  <MenuItem key={p.id} value={p.id}>
                    {p.name}
                  </MenuItem>
                ))
              ) : (
                <MenuItem value="">No projects</MenuItem>
              )
            ) : hasActivities ? (
              activities.map((a) => (
                <MenuItem key={a.id} value={a.id}>
                  {a.name}
                </MenuItem>
              ))
            ) : (
              <MenuItem value="">No activities</MenuItem>
            )}
          </DnaSelect>
        </DnaFormField>

        <DnaFormField label="Work date">
          <DnaTextField
            type="date"
            value={workDate}
            onChange={(e) => setWorkDate(e.target.value)}
            slotProps={{
              input: { inputProps: { min: weekStart, max: weekEnd } },
            }}
            disabled={isDisabled}
            data-testid="timesheet-entry-date"
          />
        </DnaFormField>

        <DnaFormField label="Minutes">
          <DnaTextField
            type="number"
            value={minutes}
            onChange={(e) => setMinutes(e.target.value)}
            slotProps={{ input: { inputProps: { min: 1, max: 1440 } } }}
            disabled={isDisabled}
            data-testid="timesheet-entry-minutes"
          />
        </DnaFormField>

        <DnaFormField label="Description">
          <DnaTextField
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="What did you work on?"
            disabled={isDisabled}
            data-testid="timesheet-entry-description"
          />
        </DnaFormField>

        <Box sx={{ gridColumn: { md: "1 / -1" } }}>
          <DnaButton
            type="submit"
            size="small"
            disabled={isSubmitting || !hasValidTarget || isDisabled}
            data-testid="timesheet-entry-submit"
          >
            {isSubmitting ? "Saving\u2026" : "Add entry"}
          </DnaButton>
        </Box>
      </Box>
    </DnaSection>
  );
}

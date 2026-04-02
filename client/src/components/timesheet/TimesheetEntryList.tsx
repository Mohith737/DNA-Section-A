import Typography from "@mui/material/Typography";
import { DnaSection, DnaTable, DnaSkeleton } from "../../design-system";
import type { ReactNode } from "react";
import { TimesheetEntryRow } from "./TimesheetEntryRow";
import type { Activity, Project, TimesheetEntry } from "../../lib/api";

type EditDraft = { minutes: string; description: string };

type TimesheetEntryListProps = {
  entries: TimesheetEntry[];
  projects: Project[];
  activities: Activity[];
  isLoading: boolean;
  isSubmitted: boolean;
  /* editing */
  editingEntryId: number | null;
  editDraft: EditDraft;
  isSaving: boolean;
  onEdit: (entry: TimesheetEntry) => void;
  onSave: () => void;
  onCancel: () => void;
  onDelete: (entryId: number) => void;
  onDraftChange: (field: keyof EditDraft, value: string) => void;
  actions?: ReactNode;
};

const COLUMNS = [
  { key: "type", label: "Type", width: "12%" },
  { key: "name", label: "Work item", width: "22%" },
  { key: "date", label: "Date", width: "15%" },
  { key: "minutes", label: "Minutes", width: "15%" },
  { key: "description", label: "Description" },
  { key: "actions", label: "", width: 100, align: "right" as const },
];

/**
 * Renders the list of timesheet entries in a table.
 * Delegates row rendering (view/edit) to TimesheetEntryRow.
 */
export function TimesheetEntryList({
  entries,
  projects,
  activities,
  isLoading,
  isSubmitted,
  editingEntryId,
  editDraft,
  isSaving,
  onEdit,
  onSave,
  onCancel,
  onDelete,
  onDraftChange,
  actions,
}: TimesheetEntryListProps) {
  const projectMap = new Map(projects.map((p) => [p.id, p.name]));
  const activityMap = new Map(activities.map((a) => [a.id, a.name]));

  return (
    <DnaSection title="Entries" actions={actions}>
      {isLoading ? (
        <>
          <DnaSkeleton height={40} sx={{ mb: 1 }} />
          <DnaSkeleton height={40} sx={{ mb: 1 }} />
          <DnaSkeleton height={40} />
        </>
      ) : entries.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          No entries yet for this week.
        </Typography>
      ) : (
        <DnaTable columns={COLUMNS} data-testid="timesheet-entry-list">
          {entries.map((entry) => (
            <TimesheetEntryRow
              key={entry.id}
              entryId={entry.id}
              workItemType={entry.project_id ? "Project" : "Activity"}
              workItemName={
                entry.project_id
                  ? projectMap.get(entry.project_id) ??
                    `Project ${entry.project_id}`
                  : activityMap.get(entry.activity_id ?? -1) ??
                    `Activity ${entry.activity_id ?? "Unknown"}`
              }
              workDate={entry.work_date}
              minutes={entry.minutes}
              description={entry.description}
              isEditing={editingEntryId === entry.id}
              isSubmitted={isSubmitted}
              editDraft={editDraft}
              isSaving={isSaving}
              onEdit={() => onEdit(entry)}
              onSave={onSave}
              onCancel={onCancel}
              onDelete={() => onDelete(entry.id)}
              onDraftChange={onDraftChange}
            />
          ))}
        </DnaTable>
      )}
    </DnaSection>
  );
}

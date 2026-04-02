import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import Box from "@mui/material/Box";
import { useMemo, useState } from "react";
import {
  DnaButton,
  DnaCard,
  DnaChip,
  DnaConfirmDialog,
  DnaFormField,
  DnaSection,
  DnaTextField,
} from "../../design-system";
import { formatDate } from "../../lib/date";
import type { Holiday } from "../../lib/api";

type HolidayListProps = {
  upcoming: Holiday[];
  past: Holiday[];
  isAdmin?: boolean;
  isBusy?: boolean;
  onCreate?: (payload: HolidayFormPayload) => Promise<unknown>;
  onUpdate?: (payload: HolidayUpdatePayload) => Promise<unknown>;
  onDelete?: (holidayId: number) => Promise<unknown>;
};

type HolidaySectionProps = {
  title: string;
  holidays: Holiday[];
  testId: string;
  isAdmin: boolean;
  isBusy: boolean;
  onUpdate?: (payload: HolidayUpdatePayload) => Promise<unknown>;
  onDelete?: (holidayId: number) => Promise<unknown>;
};

type HolidayFormPayload = {
  name: string;
  date: string;
};

type HolidayUpdatePayload = HolidayFormPayload & {
  id: number;
};

function HolidaySection({
  title,
  holidays,
  testId,
  isAdmin,
  isBusy,
  onUpdate,
  onDelete,
}: HolidaySectionProps) {
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState("");
  const [editDate, setEditDate] = useState("");
  const [deleteTarget, setDeleteTarget] = useState<Holiday | null>(null);

  const startEdit = (holiday: Holiday) => {
    setEditingId(holiday.id);
    setEditName(holiday.name);
    setEditDate(holiday.date);
  };

  const cancelEdit = () => {
    setEditingId(null);
    setEditName("");
    setEditDate("");
  };

  const saveEdit = async () => {
    if (!onUpdate || editingId === null) return;
    await onUpdate({ id: editingId, name: editName.trim(), date: editDate });
    cancelEdit();
  };

  const confirmDelete = async () => {
    if (!deleteTarget || !onDelete) return;
    const id = deleteTarget.id;
    setDeleteTarget(null);
    await onDelete(id);
  };

  return (
    <DnaSection title={title}>
      {holidays.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          No holidays to show.
        </Typography>
      ) : (
        <Stack spacing={1.5} data-testid={testId}>
          {holidays.map((holiday) => (
            <DnaCard
              key={holiday.id}
              sx={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 2,
                flexWrap: "wrap",
              }}
              data-testid={`holiday-item-${holiday.id}`}
            >
              <Box sx={{ flex: "1 1 auto", minWidth: 220 }}>
                {editingId === holiday.id ? (
                  <Stack spacing={1.5}>
                    <DnaFormField label="Holiday name">
                      <DnaTextField
                        value={editName}
                        onChange={(event) => setEditName(event.target.value)}
                        placeholder="Enter holiday name"
                        size="small"
                      />
                    </DnaFormField>
                    <DnaFormField label="Date">
                      <DnaTextField
                        type="date"
                        value={editDate}
                        onChange={(event) => setEditDate(event.target.value)}
                        size="small"
                      />
                    </DnaFormField>
                  </Stack>
                ) : (
                  <>
                    <Typography variant="body2" fontWeight={600}>
                      {holiday.name}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {formatDate(new Date(holiday.date))}
                    </Typography>
                  </>
                )}
              </Box>
              <Box
                sx={{
                  display: "flex",
                  alignItems: "center",
                  gap: 1,
                  flexWrap: "wrap",
                }}
              >
                <DnaChip label={new Date(holiday.date).toLocaleDateString()} />
                {isAdmin ? (
                  editingId === holiday.id ? (
                    <>
                      <DnaButton
                        size="small"
                        onClick={saveEdit}
                        disabled={isBusy || editName.trim().length === 0 || !editDate}
                      >
                        Save
                      </DnaButton>
                      <DnaButton
                        size="small"
                        variant="outlined"
                        onClick={cancelEdit}
                        disabled={isBusy}
                      >
                        Cancel
                      </DnaButton>
                    </>
                  ) : (
                    <>
                      <DnaButton
                        size="small"
                        variant="outlined"
                        onClick={() => startEdit(holiday)}
                        disabled={isBusy}
                      >
                        Edit
                      </DnaButton>
                      <DnaButton
                        size="small"
                        color="error"
                        onClick={() => setDeleteTarget(holiday)}
                        disabled={isBusy}
                      >
                        Delete
                      </DnaButton>
                    </>
                  )
                ) : null}
              </Box>
            </DnaCard>
          ))}
          {deleteTarget ? (
            <DnaConfirmDialog
              open
              title="Delete holiday?"
              message={`Delete ${deleteTarget.name}? This cannot be undone.`}
              confirmLabel="Delete"
              onConfirm={confirmDelete}
              onCancel={() => setDeleteTarget(null)}
            />
          ) : null}
        </Stack>
      )}
    </DnaSection>
  );
}

/**
 * HolidayList – renders upcoming and past holiday sections.
 */
export function HolidayList({
  upcoming,
  past,
  isAdmin = false,
  isBusy = false,
  onCreate,
  onUpdate,
  onDelete,
}: HolidayListProps) {
  const [newName, setNewName] = useState("");
  const [newDate, setNewDate] = useState("");

  const isCreateDisabled = useMemo(
    () => isBusy || newName.trim().length === 0 || newDate.length === 0,
    [isBusy, newName, newDate],
  );

  const handleCreate = async () => {
    if (!onCreate || isCreateDisabled) return;
    await onCreate({ name: newName.trim(), date: newDate });
    setNewName("");
    setNewDate("");
  };

  return (
    <Stack spacing={3}>
      {isAdmin ? (
        <DnaCard>
          <Stack spacing={2}>
            <Typography variant="subtitle1">Manage holidays</Typography>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={2} alignItems="end">
              <DnaFormField label="Holiday name">
                <DnaTextField
                  value={newName}
                  onChange={(event) => setNewName(event.target.value)}
                  placeholder="Enter holiday name"
                  size="small"
                />
              </DnaFormField>
              <DnaFormField label="Date">
                <DnaTextField
                  type="date"
                  value={newDate}
                  onChange={(event) => setNewDate(event.target.value)}
                  size="small"
                />
              </DnaFormField>
              <DnaButton size="small" onClick={handleCreate} disabled={isCreateDisabled}>
                Add holiday
              </DnaButton>
            </Stack>
          </Stack>
        </DnaCard>
      ) : null}
      <HolidaySection
        title="Upcoming"
        holidays={upcoming}
        testId="holidays-upcoming"
        isAdmin={isAdmin}
        isBusy={isBusy}
        onUpdate={onUpdate}
        onDelete={onDelete}
      />
      <HolidaySection
        title="Past"
        holidays={past}
        testId="holidays-past"
        isAdmin={isAdmin}
        isBusy={isBusy}
        onUpdate={onUpdate}
        onDelete={onDelete}
      />
    </Stack>
  );
}

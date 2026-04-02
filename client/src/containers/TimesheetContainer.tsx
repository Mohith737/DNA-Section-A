import { useEffect, useMemo, useState } from "react";
import Box from "@mui/material/Box";
import { useSearchParams } from "react-router-dom";
import {
  useTimesheetEntries,
  useTimesheetWeeks,
  useProjects,
  useActivities,
  useCreateEntry,
  useUpdateEntry,
  useDeleteEntry,
  useSubmitWeek,
  useBulkUploadEntries,
  useHolidays,
} from "../data";
import { useAppStore } from "../store/useAppStore";
import { addDays, formatRange, startOfWeek, toDateInputValue } from "../lib/date";
import {
  TimesheetWeekHeader,
  TimesheetEntryForm,
  TimesheetEntryList,
  TimesheetBulkUpload,
  TimesheetExportDialog,
} from "../components/timesheet";

/**
 * TimesheetContainer – wires React Query data, Zustand UI state,
 * and mutations to the stateless timesheet components.
 */
export function TimesheetContainer() {
  /* ── Week dates ── */
  const [searchParams, setSearchParams] = useSearchParams();
  const currentWeekStart = useMemo(() => startOfWeek(new Date()), []);
  const weekParam = searchParams.get("week");
  const parsedWeek = useMemo(() => {
    if (!weekParam) return null;
    const parsed = new Date(weekParam);
    return Number.isNaN(parsed.getTime()) ? null : parsed;
  }, [weekParam]);
  const weekStart = useMemo(
    () => startOfWeek(parsedWeek ?? currentWeekStart),
    [parsedWeek, currentWeekStart],
  );
  const weekEnd = useMemo(() => addDays(weekStart, 6), [weekStart]);
  const weekStartStr = toDateInputValue(weekStart);
  const weekEndStr = toDateInputValue(weekEnd);
  const weekLabel = formatRange(weekStart, weekEnd);
  const weekStartYear = weekStart.getFullYear();
  const weekEndYear = weekEnd.getFullYear();
  const isCurrentWeek = weekStartStr === toDateInputValue(currentWeekStart);

  useEffect(() => {
    if (weekParam === weekStartStr) return;
    const next = new URLSearchParams(searchParams);
    next.set("week", weekStartStr);
    setSearchParams(next, { replace: true });
  }, [searchParams, setSearchParams, weekParam, weekStartStr]);

  /* ── Queries ── */
  const { data: entries = [], isLoading: entriesLoading } = useTimesheetEntries(
    weekStartStr,
    weekEndStr,
  );
  const { data: weeks = [] } = useTimesheetWeeks(weekStartStr, weekEndStr);
  const { data: projects = [] } = useProjects();
  const { data: activities = [] } = useActivities();
  const { data: startYearHolidays = [] } = useHolidays(weekStartYear);
  const { data: endYearHolidays = [] } = useHolidays(weekEndYear, {
    enabled: weekEndYear !== weekStartYear,
  });

  /* ── Derived state ── */
  const currentWeek = weeks[0];
  const status = currentWeek?.status ?? "draft";
  const isSubmitted = ["submitted", "manager_approved", "hr_approved", "approved"].includes(
    status,
  );
  const totalMinutes = entries.reduce((sum, e) => sum + e.minutes, 0);
  const holidays =
    weekStartYear === weekEndYear
      ? startYearHolidays
      : [...startYearHolidays, ...endYearHolidays];
  const holidayMap = useMemo(() => new Map(holidays.map((h) => [h.date, h.name])), [
    holidays,
  ]);
  const weekDays = useMemo(() => {
    return Array.from({ length: 7 }, (_, i) => {
      const date = addDays(weekStart, i);
      const dateStr = toDateInputValue(date);
      const label = date.toLocaleDateString(undefined, {
        weekday: "short",
        month: "short",
        day: "numeric",
      });
      const holidayName = holidayMap.get(dateStr);
      return {
        date: dateStr,
        label,
        isHoliday: Boolean(holidayName),
        holidayName,
      };
    });
  }, [holidayMap, weekStart]);

  /* ── Mutations ── */
  const createEntry = useCreateEntry(weekStartStr);
  const updateEntry = useUpdateEntry(weekStartStr);
  const deleteEntry = useDeleteEntry(weekStartStr);
  const submitWeek = useSubmitWeek(weekStartStr);
  const bulkUploadEntries = useBulkUploadEntries(weekStartStr);
  const [isExporting, setIsExporting] = useState(false);

  /* ── Zustand store (UI editing state) ── */
  const {
    editingEntryId,
    editDraft,
    startEditing,
    cancelEditing,
    updateEditDraft,
  } = useAppStore();

  useEffect(() => {
    cancelEditing();
  }, [cancelEditing, weekStartStr]);

  /* ── Handlers ── */
  const handleSaveEdit = () => {
    if (editingEntryId == null) return;
    updateEntry.mutate(
      {
        id: editingEntryId,
        minutes: Number(editDraft.minutes),
        description:
          editDraft.description.length > 0 ? editDraft.description : undefined,
      },
      { onSuccess: cancelEditing },
    );
  };

  const handleExport = async (fromDate: string, toDate: string) => {
    if (isExporting) return;
    setIsExporting(true);
    try {
      const response = await fetch(
        `/api/v1/timesheets/entries/export?from=${fromDate}&to=${toDate}`,
        { credentials: "include" },
      );
      if (!response.ok) {
        const message = await response.text();
        throw new Error(message || response.statusText);
      }
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      const contentDisposition = response.headers.get("Content-Disposition") ?? "";
      const match = contentDisposition.match(/filename="(?<name>[^"]+)"/);
      link.href = url;
      link.download = match?.groups?.name ?? "timesheets_export.csv";
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <Box
      sx={{ display: "flex", flexDirection: "column", gap: 3 }}
      data-testid="timesheet-page"
    >
      <TimesheetWeekHeader
        weekLabel={weekLabel}
        status={status}
        totalMinutes={totalMinutes}
        isSubmitting={submitWeek.isPending}
        onSubmit={() => submitWeek.mutate()}
        weekDays={weekDays}
        isCurrentWeek={isCurrentWeek}
        onPrevWeek={() => {
          const prevWeek = addDays(weekStart, -7);
          const next = new URLSearchParams(searchParams);
          next.set("week", toDateInputValue(prevWeek));
          setSearchParams(next);
        }}
        onNextWeek={() => {
          const nextWeek = addDays(weekStart, 7);
          const next = new URLSearchParams(searchParams);
          next.set("week", toDateInputValue(nextWeek));
          setSearchParams(next);
        }}
        onCurrentWeek={() => {
          const next = new URLSearchParams(searchParams);
          next.set("week", toDateInputValue(currentWeekStart));
          setSearchParams(next);
        }}
      />

      <TimesheetEntryForm
        projects={projects}
        activities={activities}
        weekStart={weekStartStr}
        weekEnd={weekEndStr}
        isDisabled={isSubmitted}
        isSubmitting={createEntry.isPending}
        onSubmit={(payload) => createEntry.mutate(payload)}
      />

      <TimesheetBulkUpload
        isDisabled={isSubmitted}
        isUploading={bulkUploadEntries.isPending}
        onUpload={(file) => bulkUploadEntries.mutateAsync(file)}
      />

      <TimesheetEntryList
        entries={entries}
        projects={projects}
        activities={activities}
        isLoading={entriesLoading}
        isSubmitted={isSubmitted}
        editingEntryId={editingEntryId}
        editDraft={editDraft}
        isSaving={updateEntry.isPending}
        onEdit={(entry) =>
          startEditing(entry.id, entry.minutes, entry.description ?? "")
        }
        onSave={handleSaveEdit}
        onCancel={cancelEditing}
        onDelete={(id) => deleteEntry.mutate(id)}
        onDraftChange={updateEditDraft}
        actions={
          <TimesheetExportDialog
            initialFrom={weekStartStr}
            initialTo={weekEndStr}
            isExporting={isExporting}
            onExport={handleExport}
          />
        }
      />
    </Box>
  );
}

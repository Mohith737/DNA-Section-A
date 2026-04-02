from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import cast

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.core.exceptions import AppError, NotFoundError
from app.core.validators import (
    validate_description_no_leading_trailing_spaces,
    validate_work_date_not_future,
)
from app.db.models import (
    Activity,
    Project,
    TimesheetApproval,
    TimesheetApprovalAction,
    TimesheetEntry,
    TimesheetStatus,
    TimesheetWeek,
    User,
)
from app.services.utils import require_found

_CSV_REQUIRED_COLUMNS = ("project", "date", "hours", "minutes")
_CSV_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class BulkUploadRowFieldError:
    field: str
    message: str


@dataclass(frozen=True)
class BulkUploadRowError:
    row_number: int
    row: dict[str, str]
    errors: list[BulkUploadRowFieldError]


@dataclass(frozen=True)
class BulkCreateEntriesFromCsvResult:
    created_entries: list[TimesheetEntry]
    file_errors: list[str]
    row_errors: list[BulkUploadRowError]

    @property
    def has_errors(self) -> bool:
        return bool(self.file_errors or self.row_errors)


@dataclass(frozen=True)
class TimesheetExportRow:
    work_date: date
    work_item_type: str
    work_item_name: str
    minutes: int
    description: str | None
    week_status: str


def _week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


async def _get_week(session: AsyncSession, user_id: int, week_start: date) -> TimesheetWeek | None:
    result = await session.execute(
        select(TimesheetWeek).where(
            and_(TimesheetWeek.user_id == user_id, TimesheetWeek.week_start == week_start)
        )
    )
    return result.scalar_one_or_none()


async def _ensure_week_editable(session: AsyncSession, user_id: int, work_date: date) -> None:
    week = await _get_week(session, user_id, _week_start(work_date))
    if week and week.status in {
        TimesheetStatus.submitted,
        TimesheetStatus.manager_approved,
        TimesheetStatus.hr_approved,
        TimesheetStatus.approved,
    }:
        raise AppError("Week is submitted", code="week_submitted")


def _normalize_csv_header(value: str | None) -> str:
    if value is None:
        return ""
    return value.strip().lower()


def _parse_csv_date(value: str) -> date | None:
    if not _CSV_DATE_PATTERN.match(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


async def _get_week_by_id(session: AsyncSession, week_id: int) -> TimesheetWeek:
    week = await session.get(TimesheetWeek, week_id)
    return require_found(week, "Timesheet week not found")


async def list_entries(
    session: AsyncSession, user_id: int, from_date: date, to_date: date
) -> list[TimesheetEntry]:
    result = await session.execute(
        select(TimesheetEntry).where(
            and_(
                TimesheetEntry.user_id == user_id,
                TimesheetEntry.work_date >= from_date,
                TimesheetEntry.work_date <= to_date,
            )
        )
    )
    return list(result.scalars().all())


async def list_entries_for_export(
    session: AsyncSession, user_id: int, from_date: date, to_date: date
) -> list[TimesheetExportRow]:
    result = await session.execute(
        select(TimesheetEntry)
        .where(
            and_(
                TimesheetEntry.user_id == user_id,
                TimesheetEntry.work_date >= from_date,
                TimesheetEntry.work_date <= to_date,
            )
        )
        .order_by(TimesheetEntry.work_date, TimesheetEntry.id)
        .options(selectinload(TimesheetEntry.project), selectinload(TimesheetEntry.activity))
    )
    entries = list(result.scalars().all())
    if not entries:
        return []

    week_starts = {_week_start(entry.work_date) for entry in entries}
    week_status_by_start: dict[date, str] = {
        week_start: TimesheetStatus.draft.value for week_start in week_starts
    }
    result = await session.execute(
        select(TimesheetWeek).where(
            and_(TimesheetWeek.user_id == user_id, TimesheetWeek.week_start.in_(week_starts))
        )
    )
    weeks = cast(list[TimesheetWeek], result.scalars().all())
    for week in weeks:
        status = week.status.value if isinstance(week.status, TimesheetStatus) else str(week.status)
        week_status_by_start[week.week_start] = status

    rows: list[TimesheetExportRow] = []
    for entry in entries:
        if entry.project is not None:
            work_item_type = "project"
            work_item_name = entry.project.name
        elif entry.activity is not None:
            work_item_type = "activity"
            work_item_name = entry.activity.name
        else:
            work_item_type = "unknown"
            work_item_name = "Unknown"
        rows.append(
            TimesheetExportRow(
                work_date=entry.work_date,
                work_item_type=work_item_type,
                work_item_name=work_item_name,
                minutes=entry.minutes,
                description=entry.description,
                week_status=week_status_by_start[_week_start(entry.work_date)],
            )
        )
    return rows


async def get_entry(session: AsyncSession, user_id: int, entry_id: int) -> TimesheetEntry:
    entry = await session.get(TimesheetEntry, entry_id)
    entry = require_found(entry, "Timesheet entry not found")
    if entry.user_id != user_id:
        raise NotFoundError("Timesheet entry not found")
    return entry


async def create_entry(
    session: AsyncSession,
    user_id: int,
    project_id: int | None,
    activity_id: int | None,
    work_date: date,
    minutes: int,
    description: str | None,
) -> TimesheetEntry:
    await _ensure_week_editable(session, user_id, work_date)

    if (project_id is None and activity_id is None) or (
        project_id is not None and activity_id is not None
    ):
        raise AppError("Entry must reference either a project or an activity", code="entry_target")
    if project_id is not None:
        project = await session.get(Project, project_id)
        require_found(project, "Project not found")
    if activity_id is not None:
        activity = await session.get(Activity, activity_id)
        require_found(activity, "Activity not found")

    entry = TimesheetEntry(
        user_id=user_id,
        project_id=project_id,
        activity_id=activity_id,
        work_date=work_date,
        minutes=minutes,
        description=description,
    )
    session.add(entry)
    await session.commit()
    await session.refresh(entry)
    return entry


async def bulk_create_entries_from_csv(
    session: AsyncSession,
    user_id: int,
    csv_bytes: bytes,
) -> BulkCreateEntriesFromCsvResult:
    file_errors: list[str] = []
    row_errors: list[BulkUploadRowError] = []

    try:
        csv_text = csv_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return BulkCreateEntriesFromCsvResult(
            created_entries=[],
            file_errors=["Unable to decode CSV file as UTF-8"],
            row_errors=[],
        )

    reader = csv.DictReader(io.StringIO(csv_text))
    fieldnames = reader.fieldnames
    if fieldnames is None:
        return BulkCreateEntriesFromCsvResult(
            created_entries=[],
            file_errors=["CSV file is missing a header row"],
            row_errors=[],
        )

    normalized_headers = [_normalize_csv_header(name) for name in fieldnames]
    missing_headers = [
        column for column in _CSV_REQUIRED_COLUMNS if column not in normalized_headers
    ]
    if missing_headers:
        return BulkCreateEntriesFromCsvResult(
            created_entries=[],
            file_errors=[f"Missing required columns: {', '.join(missing_headers)}"],
            row_errors=[],
        )

    parsed_rows: list[tuple[int, dict[str, str]]] = []
    for row_number, raw_row in enumerate(reader, start=2):
        normalized_row: dict[str, str] = {}
        for original_header, normalized_header in zip(fieldnames, normalized_headers, strict=False):
            if normalized_header == "":
                continue
            value = raw_row.get(original_header, "")
            normalized_row[normalized_header] = value.strip() if isinstance(value, str) else ""

        if not normalized_row or all(value == "" for value in normalized_row.values()):
            continue

        parsed_rows.append((row_number, normalized_row))

    project_ids = {
        int(row["project"]) for _, row in parsed_rows if row.get("project", "").isdigit()
    }
    project_names = {
        row["project"].lower()
        for _, row in parsed_rows
        if row.get("project", "") and not row["project"].isdigit()
    }

    projects_by_id: dict[int, Project] = {}
    if project_ids:
        result = await session.execute(select(Project).where(Project.id.in_(project_ids)))
        projects_by_id = {project.id: project for project in result.scalars().all()}

    projects_by_name: dict[str, list[Project]] = {}
    if project_names:
        result = await session.execute(
            select(Project).where(func.lower(Project.name).in_(project_names))
        )
        for project in result.scalars().all():
            key = project.name.strip().lower()
            projects_by_name.setdefault(key, []).append(project)

    entries_to_create: list[TimesheetEntry] = []
    for row_number, row in parsed_rows:
        errors: list[BulkUploadRowFieldError] = []

        project_value = row.get("project", "")
        date_value = row.get("date", "")
        hours_value = row.get("hours", "")
        minutes_value = row.get("minutes", "")
        description_value = row.get("description", "")

        if project_value == "":
            errors.append(BulkUploadRowFieldError(field="project", message="Project is required"))
        if date_value == "":
            errors.append(BulkUploadRowFieldError(field="date", message="Date is required"))
        if hours_value == "":
            errors.append(BulkUploadRowFieldError(field="hours", message="Hours is required"))
        if minutes_value == "":
            errors.append(BulkUploadRowFieldError(field="minutes", message="Minutes is required"))

        project_id: int | None = None
        if project_value:
            if project_value.isdigit():
                numeric_id = int(project_value)
                if numeric_id <= 0:
                    errors.append(
                        BulkUploadRowFieldError(
                            field="project", message="Project ID must be positive"
                        )
                    )
                elif numeric_id not in projects_by_id:
                    errors.append(
                        BulkUploadRowFieldError(field="project", message="Unknown project ID")
                    )
                else:
                    project_id = numeric_id
            else:
                matches = projects_by_name.get(project_value.lower(), [])
                if len(matches) == 0:
                    errors.append(
                        BulkUploadRowFieldError(field="project", message="Unknown project name")
                    )
                elif len(matches) > 1:
                    errors.append(
                        BulkUploadRowFieldError(
                            field="project",
                            message="Project name is ambiguous; use ID",
                        )
                    )
                else:
                    project_id = matches[0].id

        work_date: date | None = None
        if date_value:
            work_date = _parse_csv_date(date_value)
            if work_date is None:
                errors.append(
                    BulkUploadRowFieldError(field="date", message="Date must be YYYY-MM-DD")
                )
            else:
                try:
                    validate_work_date_not_future(work_date)
                except ValueError as exc:
                    errors.append(BulkUploadRowFieldError(field="date", message=str(exc)))

        hours: int | None = None
        if hours_value:
            try:
                hours = int(hours_value)
            except ValueError:
                errors.append(
                    BulkUploadRowFieldError(field="hours", message="Hours must be an integer")
                )
            else:
                if hours < 0:
                    errors.append(
                        BulkUploadRowFieldError(
                            field="hours",
                            message="Hours must be greater than or equal to 0",
                        )
                    )

        minutes: int | None = None
        if minutes_value:
            try:
                minutes = int(minutes_value)
            except ValueError:
                errors.append(
                    BulkUploadRowFieldError(field="minutes", message="Minutes must be an integer")
                )
            else:
                if minutes < 0 or minutes > 59:
                    errors.append(
                        BulkUploadRowFieldError(
                            field="minutes",
                            message="Minutes must be between 0 and 59",
                        )
                    )

        total_minutes: int | None = None
        if hours is not None and minutes is not None:
            total_minutes = (hours * 60) + minutes
            if total_minutes < 1:
                errors.append(
                    BulkUploadRowFieldError(
                        field="hours",
                        message="Total duration must be at least 1 minute",
                    )
                )
            elif total_minutes > 1440:
                errors.append(
                    BulkUploadRowFieldError(
                        field="hours",
                        message="Total duration cannot exceed 1440 minutes",
                    )
                )

        description: str | None = None
        if description_value != "":
            if len(description_value) > 500:
                errors.append(
                    BulkUploadRowFieldError(
                        field="description",
                        message="Description must be at most 500 characters",
                    )
                )
            else:
                try:
                    description = validate_description_no_leading_trailing_spaces(description_value)
                except ValueError as exc:
                    errors.append(BulkUploadRowFieldError(field="description", message=str(exc)))

        if work_date is not None:
            try:
                await _ensure_week_editable(session, user_id, work_date)
            except AppError as exc:
                errors.append(BulkUploadRowFieldError(field="date", message=exc.message))

        if errors:
            row_errors.append(BulkUploadRowError(row_number=row_number, row=row, errors=errors))
            continue

        if project_id is None or work_date is None or total_minutes is None:
            row_errors.append(
                BulkUploadRowError(
                    row_number=row_number,
                    row=row,
                    errors=[BulkUploadRowFieldError(field="row", message="Row is invalid")],
                )
            )
            continue

        entries_to_create.append(
            TimesheetEntry(
                user_id=user_id,
                project_id=project_id,
                work_date=work_date,
                minutes=total_minutes,
                description=description,
            )
        )

    if file_errors or row_errors:
        return BulkCreateEntriesFromCsvResult(
            created_entries=[],
            file_errors=file_errors,
            row_errors=row_errors,
        )

    session.add_all(entries_to_create)
    await session.commit()
    for entry in entries_to_create:
        await session.refresh(entry)

    return BulkCreateEntriesFromCsvResult(
        created_entries=entries_to_create,
        file_errors=[],
        row_errors=[],
    )


async def update_entry(
    session: AsyncSession,
    user_id: int,
    entry_id: int,
    minutes: int | None,
    description: str | None,
) -> TimesheetEntry:
    entry = await get_entry(session, user_id, entry_id)
    await _ensure_week_editable(session, user_id, entry.work_date)

    if minutes is not None:
        entry.minutes = minutes
    if description is not None:
        entry.description = description
    await session.commit()
    await session.refresh(entry)
    return entry


async def delete_entry(session: AsyncSession, user_id: int, entry_id: int) -> None:
    entry = await get_entry(session, user_id, entry_id)
    await _ensure_week_editable(session, user_id, entry.work_date)

    await session.delete(entry)
    await session.commit()


async def list_weeks(
    session: AsyncSession, user_id: int, from_date: date, to_date: date
) -> list[TimesheetWeek]:
    result = await session.execute(
        select(TimesheetWeek).where(
            and_(
                TimesheetWeek.user_id == user_id,
                TimesheetWeek.week_start >= from_date,
                TimesheetWeek.week_start <= to_date,
            )
        )
    )
    return list(result.scalars().all())


async def submit_week(session: AsyncSession, user_id: int, week_start: date) -> TimesheetWeek:
    normalized_week_start = _week_start(week_start)
    current_week_start = _week_start(date.today())
    if normalized_week_start > current_week_start:
        raise AppError("Cannot submit future week", code="week_future", status_code=400)

    week = await _get_week(session, user_id, week_start)
    if week is None:
        week = TimesheetWeek(user_id=user_id, week_start=week_start, status=TimesheetStatus.draft)
        session.add(week)

    if week.status in {TimesheetStatus.hr_approved, TimesheetStatus.approved}:
        raise AppError("Week is already approved", code="week_approved", status_code=400)

    if week.status == TimesheetStatus.manager_approved:
        raise AppError(
            "Week is already manager approved", code="week_manager_approved", status_code=400
        )

    if week.status == TimesheetStatus.submitted:
        return week

    from_status = week.status
    week.status = TimesheetStatus.submitted
    await _log_approval(
        session,
        week,
        actor_id=user_id,
        action=TimesheetApprovalAction.submit,
        comment=None,
        from_status=from_status,
        to_status=week.status,
    )
    await session.commit()
    await session.refresh(week)
    return week


async def manager_approve_week(
    session: AsyncSession, week_id: int, manager_id: int, comment: str | None
) -> TimesheetWeek:
    week = await _get_week_by_id(session, week_id)
    if week.status != TimesheetStatus.submitted:
        raise AppError("Week must be submitted before approval", code="week_not_submitted")
    user = await session.get(User, week.user_id)
    user = require_found(user, "User not found")
    if user.manager_id != manager_id:
        raise AppError("Forbidden", code="forbidden", status_code=403)
    from_status = week.status
    week.status = TimesheetStatus.manager_approved
    await _log_approval(
        session,
        week,
        actor_id=manager_id,
        action=TimesheetApprovalAction.manager_approve,
        comment=comment,
        from_status=from_status,
        to_status=week.status,
    )
    await session.commit()
    await session.refresh(week)
    return week


async def manager_reject_week(
    session: AsyncSession, week_id: int, manager_id: int, comment: str | None
) -> TimesheetWeek:
    week = await _get_week_by_id(session, week_id)
    if week.status != TimesheetStatus.submitted:
        raise AppError("Week must be submitted before rejection", code="week_not_submitted")
    user = await session.get(User, week.user_id)
    user = require_found(user, "User not found")
    if user.manager_id != manager_id:
        raise AppError("Forbidden", code="forbidden", status_code=403)
    from_status = week.status
    week.status = TimesheetStatus.draft
    await _log_approval(
        session,
        week,
        actor_id=manager_id,
        action=TimesheetApprovalAction.manager_reject,
        comment=comment,
        from_status=from_status,
        to_status=week.status,
    )
    await session.commit()
    await session.refresh(week)
    return week


async def hr_approve_week(
    session: AsyncSession, week_id: int, actor_id: int, comment: str | None
) -> TimesheetWeek:
    week = await _get_week_by_id(session, week_id)
    user = await session.get(User, week.user_id)
    user = require_found(user, "User not found")
    if week.status == TimesheetStatus.submitted and user.manager_id is not None:
        raise AppError("Week requires manager approval", code="week_needs_manager_approval")
    if week.status not in {
        TimesheetStatus.submitted,
        TimesheetStatus.manager_approved,
    }:
        raise AppError("Week must be approved by manager first", code="week_not_ready")
    from_status = week.status
    week.status = TimesheetStatus.hr_approved
    await _log_approval(
        session,
        week,
        actor_id=actor_id,
        action=TimesheetApprovalAction.hr_approve,
        comment=comment,
        from_status=from_status,
        to_status=week.status,
    )
    await session.commit()
    await session.refresh(week)
    return week


async def hr_reject_week(
    session: AsyncSession, week_id: int, actor_id: int, comment: str | None
) -> TimesheetWeek:
    week = await _get_week_by_id(session, week_id)
    user = await session.get(User, week.user_id)
    user = require_found(user, "User not found")
    if week.status == TimesheetStatus.submitted and user.manager_id is not None:
        raise AppError("Week requires manager approval", code="week_needs_manager_approval")
    if week.status not in {
        TimesheetStatus.submitted,
        TimesheetStatus.manager_approved,
    }:
        raise AppError("Week must be approved by manager first", code="week_not_ready")
    from_status = week.status
    week.status = TimesheetStatus.draft
    await _log_approval(
        session,
        week,
        actor_id=actor_id,
        action=TimesheetApprovalAction.hr_reject,
        comment=comment,
        from_status=from_status,
        to_status=week.status,
    )
    await session.commit()
    await session.refresh(week)
    return week


async def list_manager_approval_weeks(
    session: AsyncSession,
    manager_id: int,
    from_date: date,
    to_date: date,
) -> list[TimesheetWeek]:
    result = await session.execute(
        select(TimesheetWeek)
        .join(User, TimesheetWeek.user_id == User.id)
        .options(
            joinedload(TimesheetWeek.user),
            selectinload(TimesheetWeek.approvals).joinedload(TimesheetApproval.actor),
        )
        .where(
            and_(
                User.manager_id == manager_id,
                TimesheetWeek.week_start >= from_date,
                TimesheetWeek.week_start <= to_date,
            )
        )
    )
    return list(result.scalars().unique().all())


async def list_hr_approval_weeks(
    session: AsyncSession, from_date: date, to_date: date
) -> list[TimesheetWeek]:
    result = await session.execute(
        select(TimesheetWeek)
        .join(User, TimesheetWeek.user_id == User.id)
        .options(
            joinedload(TimesheetWeek.user),
            selectinload(TimesheetWeek.approvals).joinedload(TimesheetApproval.actor),
        )
        .where(
            and_(
                TimesheetWeek.week_start >= from_date,
                TimesheetWeek.week_start <= to_date,
                (
                    (TimesheetWeek.status == TimesheetStatus.manager_approved)
                    | (
                        (TimesheetWeek.status == TimesheetStatus.submitted)
                        & (User.manager_id.is_(None))
                    )
                    | (TimesheetWeek.status == TimesheetStatus.hr_approved)
                    | (TimesheetWeek.status == TimesheetStatus.approved)
                ),
            )
        )
    )
    return list(result.scalars().unique().all())


async def _log_approval(
    session: AsyncSession,
    week: TimesheetWeek,
    actor_id: int | None,
    action: TimesheetApprovalAction,
    comment: str | None,
    from_status: TimesheetStatus | str,
    to_status: TimesheetStatus | str,
) -> None:
    if week.id is None:
        await session.flush()
    from_status_value = (
        from_status.value if isinstance(from_status, TimesheetStatus) else str(from_status)
    )
    to_status_value = to_status.value if isinstance(to_status, TimesheetStatus) else str(to_status)
    session.add(
        TimesheetApproval(
            week_id=week.id,
            actor_id=actor_id,
            action=action.value,
            comment=comment,
            from_status=from_status_value,
            to_status=to_status_value,
        )
    )

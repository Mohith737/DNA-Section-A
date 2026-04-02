from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import cast

from sqlalchemy import and_, case, func, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.core.roles import Role
from app.db.models import (
    Client,
    Holiday,
    Project,
    TimesheetEntry,
    TimesheetStatus,
    TimesheetWeek,
    User,
)

_SUBMITTED_STATUSES = {
    TimesheetStatus.submitted.value,
    TimesheetStatus.manager_approved.value,
    TimesheetStatus.hr_approved.value,
    TimesheetStatus.approved.value,
}
_APPROVED_STATUSES = {
    TimesheetStatus.manager_approved.value,
    TimesheetStatus.hr_approved.value,
    TimesheetStatus.approved.value,
}


def _as_role(role: Role | str) -> Role:
    return role if isinstance(role, Role) else Role(role)


def _start_of_week(value: date) -> date:
    return value - timedelta(days=value.weekday())


def _week_starts_between(from_date: date, to_date: date) -> list[date]:
    if from_date > to_date:
        return []
    cursor = _start_of_week(from_date)
    limit = _start_of_week(to_date)
    weeks: list[date] = []
    while cursor <= limit:
        weeks.append(cursor)
        cursor += timedelta(days=7)
    return weeks


async def _working_days_between(session: AsyncSession, from_date: date, to_date: date) -> int:
    if from_date > to_date:
        return 0

    weekdays = 0
    cursor = from_date
    while cursor <= to_date:
        if cursor.weekday() < 5:
            weekdays += 1
        cursor += timedelta(days=1)

    holiday_rows = await session.execute(
        select(Holiday.date)
        .where(and_(Holiday.date >= from_date, Holiday.date <= to_date))
        .distinct()
    )
    holiday_weekdays = {value for value in holiday_rows.scalars().all() if value.weekday() < 5}
    return max(0, weekdays - len(holiday_weekdays))


async def _expected_minutes(
    session: AsyncSession,
    from_date: date,
    to_date: date,
    user_count: int,
) -> int:
    if user_count <= 0:
        return 0
    working_days = await _working_days_between(session, from_date, to_date)
    return working_days * 8 * 60 * user_count


async def _direct_report_ids(session: AsyncSession, manager_id: int) -> list[int]:
    rows = await session.execute(select(User.id).where(User.manager_id == manager_id))
    return [value for value in rows.scalars().all()]


async def _resolve_scope_user_ids(
    session: AsyncSession,
    actor_id: int,
    actor_role: Role | str,
    scope: str | None,
) -> list[int]:
    role = _as_role(actor_role)
    resolved_scope = (scope or "self").lower()
    if resolved_scope not in {"self", "team", "org"}:
        raise AppError("Invalid scope", code="invalid_scope", status_code=400)

    if resolved_scope == "self":
        return [actor_id]

    if resolved_scope == "team":
        if role == Role.employee:
            raise AppError("Forbidden", code="forbidden", status_code=403)
        if role == Role.manager:
            return await _direct_report_ids(session, actor_id)
        rows = await session.execute(select(User.id))
        return [value for value in rows.scalars().all()]

    if role not in {Role.hr, Role.admin}:
        raise AppError("Forbidden", code="forbidden", status_code=403)
    rows = await session.execute(select(User.id))
    return [value for value in rows.scalars().all()]


def _filter_scope_user_ids(user_ids: list[int], employee_id: int | None) -> list[int]:
    if employee_id is None:
        return user_ids
    if employee_id not in set(user_ids):
        raise AppError("Forbidden", code="forbidden", status_code=403)
    return [employee_id]


def _utilization(logged_minutes: int, expected_minutes: int) -> float:
    if expected_minutes <= 0:
        return 0.0
    return round((logged_minutes / expected_minutes) * 100.0, 2)


async def _user_map(session: AsyncSession, user_ids: list[int]) -> dict[int, tuple[str, str]]:
    if not user_ids:
        return {}
    rows = await session.execute(
        select(User.id, User.full_name, User.email).where(User.id.in_(user_ids))
    )
    return {row.id: (row.full_name, row.email) for row in rows}


async def _week_status_map(
    session: AsyncSession,
    user_ids: list[int],
    week_starts: list[date],
) -> dict[tuple[int, date], str]:
    if not user_ids or not week_starts:
        return {}
    rows = await session.execute(
        select(TimesheetWeek.user_id, TimesheetWeek.week_start, TimesheetWeek.status).where(
            and_(
                TimesheetWeek.user_id.in_(user_ids),
                TimesheetWeek.week_start.in_(week_starts),
            )
        )
    )
    result: dict[tuple[int, date], str] = {}
    for row in rows:
        status = row.status.value if isinstance(row.status, TimesheetStatus) else str(row.status)
        result[(row.user_id, row.week_start)] = status
    return result


async def get_personal_report(
    session: AsyncSession,
    actor_id: int,
    actor_role: Role | str,
    from_date: date,
    to_date: date,
    scope: str | None = None,
    employee_id: int | None = None,
    project_id: int | None = None,
    client_id: int | None = None,
) -> dict[str, int | float | str]:
    user_ids = await _resolve_scope_user_ids(session, actor_id, actor_role, scope)
    user_ids = _filter_scope_user_ids(user_ids, employee_id)

    if not user_ids:
        return {
            "scope": (scope or "self").lower(),
            "user_count": 0,
            "logged_minutes": 0,
            "billable_minutes": 0,
            "non_billable_minutes": 0,
            "expected_minutes": 0,
            "utilization_pct": 0.0,
        }

    filters = [
        TimesheetEntry.user_id.in_(user_ids),
        TimesheetEntry.work_date >= from_date,
        TimesheetEntry.work_date <= to_date,
    ]
    if project_id is not None:
        filters.append(TimesheetEntry.project_id == project_id)
    if client_id is not None:
        filters.append(Project.client_id == client_id)

    row = (
        await session.execute(
            select(
                func.coalesce(func.sum(TimesheetEntry.minutes), 0).label("logged_minutes"),
                func.coalesce(
                    func.sum(
                        case(
                            (Project.is_billable.is_(True), TimesheetEntry.minutes),
                            else_=0,
                        )
                    ),
                    0,
                ).label("billable_minutes"),
                func.coalesce(
                    func.sum(
                        case(
                            (Project.is_billable.is_(False), TimesheetEntry.minutes),
                            else_=0,
                        )
                    ),
                    0,
                ).label("non_billable_minutes"),
            )
            .select_from(TimesheetEntry)
            .join(Project, TimesheetEntry.project_id == Project.id)
            .where(and_(*filters))
        )
    ).one()

    logged_minutes = int(row.logged_minutes or 0)
    billable_minutes = int(row.billable_minutes or 0)
    non_billable_minutes = int(row.non_billable_minutes or 0)
    expected_minutes = await _expected_minutes(session, from_date, to_date, len(user_ids))
    return {
        "scope": (scope or "self").lower(),
        "user_count": len(user_ids),
        "logged_minutes": logged_minutes,
        "billable_minutes": billable_minutes,
        "non_billable_minutes": non_billable_minutes,
        "expected_minutes": expected_minutes,
        "utilization_pct": _utilization(logged_minutes, expected_minutes),
    }


async def get_project_breakdown(
    session: AsyncSession,
    actor_id: int,
    actor_role: Role | str,
    from_date: date,
    to_date: date,
    scope: str | None = None,
    employee_id: int | None = None,
    project_id: int | None = None,
    client_id: int | None = None,
) -> list[dict[str, int | float | str]]:
    user_ids = await _resolve_scope_user_ids(session, actor_id, actor_role, scope)
    user_ids = _filter_scope_user_ids(user_ids, employee_id)
    if not user_ids:
        return []

    filters = [
        TimesheetEntry.user_id.in_(user_ids),
        TimesheetEntry.work_date >= from_date,
        TimesheetEntry.work_date <= to_date,
    ]
    if project_id is not None:
        filters.append(TimesheetEntry.project_id == project_id)
    if client_id is not None:
        filters.append(Project.client_id == client_id)

    rows = await session.execute(
        select(
            Project.id.label("project_id"),
            Project.name.label("project_name"),
            Client.id.label("client_id"),
            Client.name.label("client_name"),
            func.coalesce(func.sum(TimesheetEntry.minutes), 0).label("total_minutes"),
            func.coalesce(
                func.sum(case((Project.is_billable.is_(True), TimesheetEntry.minutes), else_=0)),
                0,
            ).label("billable_minutes"),
            func.coalesce(
                func.sum(case((Project.is_billable.is_(False), TimesheetEntry.minutes), else_=0)),
                0,
            ).label("non_billable_minutes"),
        )
        .select_from(TimesheetEntry)
        .join(Project, TimesheetEntry.project_id == Project.id)
        .join(Client, Project.client_id == Client.id)
        .where(and_(*filters))
        .group_by(Project.id, Project.name, Client.id, Client.name)
        .order_by(func.sum(TimesheetEntry.minutes).desc(), Project.name.asc())
    )

    return [
        {
            "project_id": row.project_id,
            "project_name": row.project_name,
            "client_id": row.client_id,
            "client_name": row.client_name,
            "total_minutes": int(row.total_minutes or 0),
            "total_hours": round(int(row.total_minutes or 0) / 60.0, 2),
            "billable_minutes": int(row.billable_minutes or 0),
            "non_billable_minutes": int(row.non_billable_minutes or 0),
        }
        for row in rows
    ]


async def get_client_summary(
    session: AsyncSession,
    actor_id: int,
    actor_role: Role | str,
    from_date: date,
    to_date: date,
    scope: str | None = None,
    employee_id: int | None = None,
    project_id: int | None = None,
    client_id: int | None = None,
) -> list[dict[str, int | float | str]]:
    user_ids = await _resolve_scope_user_ids(session, actor_id, actor_role, scope)
    user_ids = _filter_scope_user_ids(user_ids, employee_id)
    if not user_ids:
        return []

    filters = [
        TimesheetEntry.user_id.in_(user_ids),
        TimesheetEntry.work_date >= from_date,
        TimesheetEntry.work_date <= to_date,
    ]
    if project_id is not None:
        filters.append(TimesheetEntry.project_id == project_id)
    if client_id is not None:
        filters.append(Project.client_id == client_id)

    rows = await session.execute(
        select(
            Client.id.label("client_id"),
            Client.name.label("client_name"),
            func.coalesce(func.sum(TimesheetEntry.minutes), 0).label("total_minutes"),
            func.count(func.distinct(TimesheetEntry.project_id)).label("project_count"),
        )
        .select_from(TimesheetEntry)
        .join(Project, TimesheetEntry.project_id == Project.id)
        .join(Client, Project.client_id == Client.id)
        .where(and_(*filters))
        .group_by(Client.id, Client.name)
        .order_by(func.sum(TimesheetEntry.minutes).desc(), Client.name.asc())
    )

    return [
        {
            "client_id": row.client_id,
            "client_name": row.client_name,
            "total_minutes": int(row.total_minutes or 0),
            "total_hours": round(int(row.total_minutes or 0) / 60.0, 2),
            "project_count": int(row.project_count or 0),
        }
        for row in rows
    ]


async def get_trends(
    session: AsyncSession,
    actor_id: int,
    actor_role: Role | str,
    from_date: date,
    to_date: date,
    scope: str | None = None,
    employee_id: int | None = None,
    project_id: int | None = None,
    client_id: int | None = None,
) -> list[dict[str, int | float | str]]:
    user_ids = await _resolve_scope_user_ids(session, actor_id, actor_role, scope)
    user_ids = _filter_scope_user_ids(user_ids, employee_id)
    if not user_ids:
        return []

    filters = [
        TimesheetEntry.user_id.in_(user_ids),
        TimesheetEntry.work_date >= from_date,
        TimesheetEntry.work_date <= to_date,
    ]
    if project_id is not None:
        filters.append(TimesheetEntry.project_id == project_id)
    if client_id is not None:
        filters.append(Project.client_id == client_id)

    entry_rows = await session.execute(
        select(TimesheetEntry.work_date, TimesheetEntry.minutes, Project.is_billable)
        .select_from(TimesheetEntry)
        .join(Project, TimesheetEntry.project_id == Project.id)
        .where(and_(*filters))
    )

    totals: dict[date, dict[str, int]] = defaultdict(
        lambda: {"logged_minutes": 0, "billable_minutes": 0, "non_billable_minutes": 0}
    )
    for row in entry_rows:
        week_start = _start_of_week(row.work_date)
        totals[week_start]["logged_minutes"] += int(row.minutes or 0)
        if bool(row.is_billable):
            totals[week_start]["billable_minutes"] += int(row.minutes or 0)
        else:
            totals[week_start]["non_billable_minutes"] += int(row.minutes or 0)

    result: list[dict[str, int | float | str]] = []
    for week_start in _week_starts_between(from_date, to_date):
        period_start = max(from_date, week_start)
        period_end = min(to_date, week_start + timedelta(days=6))
        expected = await _expected_minutes(session, period_start, period_end, len(user_ids))
        logged = totals[week_start]["logged_minutes"]
        result.append(
            {
                "week_start": week_start.isoformat(),
                "logged_minutes": logged,
                "billable_minutes": totals[week_start]["billable_minutes"],
                "non_billable_minutes": totals[week_start]["non_billable_minutes"],
                "expected_minutes": expected,
                "utilization_pct": _utilization(logged, expected),
            }
        )
    return result


async def get_team_overview(
    session: AsyncSession,
    actor_id: int,
    actor_role: Role | str,
    from_date: date,
    to_date: date,
    scope: str | None = None,
    employee_id: int | None = None,
    project_id: int | None = None,
    client_id: int | None = None,
) -> list[dict[str, int | float | str]]:
    resolved_scope = (scope or "team").lower()
    user_ids = await _resolve_scope_user_ids(session, actor_id, actor_role, resolved_scope)
    user_ids = _filter_scope_user_ids(user_ids, employee_id)
    if not user_ids:
        return []

    filters = [
        TimesheetEntry.user_id.in_(user_ids),
        TimesheetEntry.work_date >= from_date,
        TimesheetEntry.work_date <= to_date,
    ]
    if project_id is not None:
        filters.append(TimesheetEntry.project_id == project_id)
    if client_id is not None:
        filters.append(Project.client_id == client_id)

    entries = await session.execute(
        select(
            TimesheetEntry.user_id,
            func.coalesce(func.sum(TimesheetEntry.minutes), 0).label("minutes"),
        )
        .select_from(TimesheetEntry)
        .join(Project, TimesheetEntry.project_id == Project.id)
        .where(and_(*filters))
        .group_by(TimesheetEntry.user_id)
    )
    minutes_by_user = {row.user_id: int(row.minutes or 0) for row in entries}

    weeks = _week_starts_between(from_date, to_date)
    statuses = await _week_status_map(session, user_ids, weeks)
    users = await _user_map(session, user_ids)

    rows: list[dict[str, int | float | str]] = []
    for user_id in user_ids:
        full_name, email = users.get(user_id, ("Unknown", "unknown@unknown"))
        expected = await _expected_minutes(session, from_date, to_date, 1)
        logged = minutes_by_user.get(user_id, 0)

        submitted = 0
        approved = 0
        missing = 0
        for week_start in weeks:
            status = statuses.get((user_id, week_start), TimesheetStatus.draft.value)
            if status in _SUBMITTED_STATUSES:
                submitted += 1
            if status in _APPROVED_STATUSES:
                approved += 1
            if status == TimesheetStatus.draft.value:
                missing += 1

        state = "draft"
        if missing > 0:
            state = "missing"
        elif approved == len(weeks) and weeks:
            state = "approved"
        elif submitted > 0:
            state = "submitted"

        rows.append(
            {
                "user_id": user_id,
                "full_name": full_name,
                "email": email,
                "logged_minutes": logged,
                "expected_minutes": expected,
                "utilization_pct": _utilization(logged, expected),
                "submitted_weeks": submitted,
                "approved_weeks": approved,
                "missing_weeks": missing,
                "submission_status": state,
            }
        )

    return sorted(rows, key=lambda item: str(item["full_name"]).lower())


async def get_missing_timesheets(
    session: AsyncSession,
    actor_id: int,
    actor_role: Role | str,
    from_date: date,
    to_date: date,
    scope: str | None = None,
    employee_id: int | None = None,
) -> list[dict[str, int | str | list[str]]]:
    resolved_scope = (scope or "team").lower()
    user_ids = await _resolve_scope_user_ids(session, actor_id, actor_role, resolved_scope)
    user_ids = _filter_scope_user_ids(user_ids, employee_id)
    if not user_ids:
        return []

    weeks = _week_starts_between(from_date, to_date)
    statuses = await _week_status_map(session, user_ids, weeks)
    users = await _user_map(session, user_ids)

    rows: list[dict[str, int | str | list[str]]] = []
    for user_id in user_ids:
        full_name, email = users.get(user_id, ("Unknown", "unknown@unknown"))
        missing_weeks: list[str] = []
        for week_start in weeks:
            status = statuses.get((user_id, week_start), TimesheetStatus.draft.value)
            if status == TimesheetStatus.draft.value:
                missing_weeks.append(week_start.isoformat())
        if not missing_weeks:
            continue
        rows.append(
            {
                "user_id": user_id,
                "full_name": full_name,
                "email": email,
                "missing_count": len(missing_weeks),
                "missing_week_starts": missing_weeks,
            }
        )

    return sorted(
        rows,
        key=lambda item: (-cast(int, item["missing_count"]), str(item["full_name"]).lower()),
    )


async def timesheet_summary(
    session: AsyncSession, from_date: date, to_date: date
) -> list[dict[str, int | str]]:
    rows = await _timesheet_summary_rows(session, from_date, to_date)
    return rows


async def timesheet_summary_for_users(
    session: AsyncSession,
    user_ids: list[int],
    from_date: date,
    to_date: date,
) -> list[dict[str, int | str]]:
    if not user_ids:
        return []
    return await _timesheet_summary_rows(session, from_date, to_date, user_ids=user_ids)


async def _timesheet_summary_rows(
    session: AsyncSession,
    from_date: date,
    to_date: date,
    user_ids: list[int] | None = None,
) -> list[dict[str, int | str]]:
    entry_filters = [TimesheetEntry.work_date >= from_date, TimesheetEntry.work_date <= to_date]
    week_filters = [TimesheetWeek.week_start >= from_date, TimesheetWeek.week_start <= to_date]
    if user_ids is not None:
        week_filters.append(TimesheetWeek.user_id.in_(user_ids))

    entry_rows = await session.execute(
        select(
            User.id.label("user_id"),
            User.email.label("email"),
            User.full_name.label("full_name"),
            func.coalesce(func.sum(TimesheetEntry.minutes), 0).label("total_minutes"),
            func.coalesce(
                func.sum(
                    case((TimesheetEntry.activity_id.is_(None), TimesheetEntry.minutes), else_=0)
                ),
                0,
            ).label("project_minutes"),
            func.coalesce(
                func.sum(
                    case((TimesheetEntry.activity_id.is_not(None), TimesheetEntry.minutes), else_=0)
                ),
                0,
            ).label("activity_minutes"),
            func.count(TimesheetEntry.id).label("entries_count"),
            func.sum(case((TimesheetEntry.activity_id.is_(None), 1), else_=0)).label(
                "project_entries_count"
            ),
            func.sum(case((TimesheetEntry.activity_id.is_not(None), 1), else_=0)).label(
                "activity_entries_count"
            ),
        )
        .select_from(User)
        .outerjoin(
            TimesheetEntry,
            and_(TimesheetEntry.user_id == User.id, *entry_filters),
        )
        .where(User.id.in_(user_ids) if user_ids is not None else true())
        .group_by(User.id, User.email, User.full_name)
        .order_by(User.full_name.asc())
    )

    week_rows = await session.execute(
        select(
            TimesheetWeek.user_id,
            func.sum(case((TimesheetWeek.status.in_(list(_SUBMITTED_STATUSES)), 1), else_=0)).label(
                "weeks_submitted"
            ),
            func.sum(case((TimesheetWeek.status.in_(list(_APPROVED_STATUSES)), 1), else_=0)).label(
                "weeks_approved"
            ),
        )
        .where(and_(*week_filters))
        .group_by(TimesheetWeek.user_id)
    )

    week_map = {
        row.user_id: {
            "weeks_submitted": int(row.weeks_submitted or 0),
            "weeks_approved": int(row.weeks_approved or 0),
        }
        for row in week_rows
    }
    result: list[dict[str, int | str]] = []
    for row in entry_rows:
        week_data = week_map.get(row.user_id, {"weeks_submitted": 0, "weeks_approved": 0})
        result.append(
            {
                "user_id": int(row.user_id),
                "email": str(row.email),
                "full_name": str(row.full_name),
                "total_minutes": int(row.total_minutes or 0),
                "project_minutes": int(row.project_minutes or 0),
                "activity_minutes": int(row.activity_minutes or 0),
                "entries_count": int(row.entries_count or 0),
                "project_entries_count": int(row.project_entries_count or 0),
                "activity_entries_count": int(row.activity_entries_count or 0),
                "weeks_submitted": week_data["weeks_submitted"],
                "weeks_approved": week_data["weeks_approved"],
            }
        )
    return result


async def timesheet_summary_for_team(
    session: AsyncSession,
    manager_id: int,
    from_date: date,
    to_date: date,
) -> list[dict[str, int | str]]:
    """Return summary rows for direct reports of a manager."""
    user_ids = await _direct_report_ids(session, manager_id)
    return await timesheet_summary_for_users(session, user_ids, from_date, to_date)

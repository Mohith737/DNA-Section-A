from __future__ import annotations

from datetime import date
from typing import cast

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.auth.models import UserPrincipal
from app.auth.permissions import require_permission
from app.core.roles import Permission
from app.services import reports as report_service

router = APIRouter()


class TimesheetSummaryOut(BaseModel):
    user_id: int
    email: str
    full_name: str
    total_minutes: int
    project_minutes: int
    activity_minutes: int
    entries_count: int
    project_entries_count: int
    activity_entries_count: int
    weeks_submitted: int
    weeks_approved: int


class PersonalReportOut(BaseModel):
    scope: str
    user_count: int
    logged_minutes: int
    billable_minutes: int
    non_billable_minutes: int
    expected_minutes: int
    utilization_pct: float


class ProjectBreakdownOut(BaseModel):
    project_id: int
    project_name: str
    client_id: int
    client_name: str
    total_minutes: int
    total_hours: float
    billable_minutes: int
    non_billable_minutes: int


class ClientSummaryOut(BaseModel):
    client_id: int
    client_name: str
    total_minutes: int
    total_hours: float
    project_count: int


class TrendOut(BaseModel):
    week_start: str
    logged_minutes: int
    billable_minutes: int
    non_billable_minutes: int
    expected_minutes: int
    utilization_pct: float


class TeamOverviewOut(BaseModel):
    user_id: int
    full_name: str
    email: str
    logged_minutes: int
    expected_minutes: int
    utilization_pct: float
    submitted_weeks: int
    approved_weeks: int
    missing_weeks: int
    submission_status: str


class MissingTimesheetOut(BaseModel):
    user_id: int
    full_name: str
    email: str
    missing_count: int
    missing_week_starts: list[str]


def _actor(request: Request) -> UserPrincipal:
    return cast(UserPrincipal, request.state.user)


@router.get("/timesheets", response_model=list[TimesheetSummaryOut])
async def timesheet_summary(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.view_org_reports)),
) -> list[TimesheetSummaryOut]:
    rows = await report_service.timesheet_summary(session, from_date, to_date)
    return [TimesheetSummaryOut.model_validate(row) for row in rows]


@router.get("/timesheets/team", response_model=list[TimesheetSummaryOut])
async def timesheet_summary_for_team(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    session: AsyncSession = Depends(db_session),
    user: UserPrincipal = Depends(require_permission(Permission.view_team_reports)),
) -> list[TimesheetSummaryOut]:
    rows = await report_service.timesheet_summary_for_team(session, user.id, from_date, to_date)
    return [TimesheetSummaryOut.model_validate(row) for row in rows]


@router.get("/personal", response_model=PersonalReportOut)
async def personal_report(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    scope: str | None = Query(default=None),
    employee_id: int | None = Query(default=None),
    project_id: int | None = Query(default=None),
    client_id: int | None = Query(default=None),
    session: AsyncSession = Depends(db_session),
) -> PersonalReportOut:
    user = _actor(request)
    row = await report_service.get_personal_report(
        session=session,
        actor_id=user.id,
        actor_role=user.role,
        from_date=from_date,
        to_date=to_date,
        scope=scope,
        employee_id=employee_id,
        project_id=project_id,
        client_id=client_id,
    )
    return PersonalReportOut.model_validate(row)


@router.get("/projects", response_model=list[ProjectBreakdownOut])
async def projects_report(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    scope: str | None = Query(default=None),
    employee_id: int | None = Query(default=None),
    project_id: int | None = Query(default=None),
    client_id: int | None = Query(default=None),
    session: AsyncSession = Depends(db_session),
) -> list[ProjectBreakdownOut]:
    user = _actor(request)
    rows = await report_service.get_project_breakdown(
        session=session,
        actor_id=user.id,
        actor_role=user.role,
        from_date=from_date,
        to_date=to_date,
        scope=scope,
        employee_id=employee_id,
        project_id=project_id,
        client_id=client_id,
    )
    return [ProjectBreakdownOut.model_validate(row) for row in rows]


@router.get("/clients", response_model=list[ClientSummaryOut])
async def clients_report(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    scope: str | None = Query(default=None),
    employee_id: int | None = Query(default=None),
    project_id: int | None = Query(default=None),
    client_id: int | None = Query(default=None),
    session: AsyncSession = Depends(db_session),
) -> list[ClientSummaryOut]:
    user = _actor(request)
    rows = await report_service.get_client_summary(
        session=session,
        actor_id=user.id,
        actor_role=user.role,
        from_date=from_date,
        to_date=to_date,
        scope=scope,
        employee_id=employee_id,
        project_id=project_id,
        client_id=client_id,
    )
    return [ClientSummaryOut.model_validate(row) for row in rows]


@router.get("/trends", response_model=list[TrendOut])
async def trends_report(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    scope: str | None = Query(default=None),
    employee_id: int | None = Query(default=None),
    project_id: int | None = Query(default=None),
    client_id: int | None = Query(default=None),
    session: AsyncSession = Depends(db_session),
) -> list[TrendOut]:
    user = _actor(request)
    rows = await report_service.get_trends(
        session=session,
        actor_id=user.id,
        actor_role=user.role,
        from_date=from_date,
        to_date=to_date,
        scope=scope,
        employee_id=employee_id,
        project_id=project_id,
        client_id=client_id,
    )
    return [TrendOut.model_validate(row) for row in rows]


@router.get("/team", response_model=list[TeamOverviewOut])
async def team_report(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    scope: str | None = Query(default=None),
    employee_id: int | None = Query(default=None),
    project_id: int | None = Query(default=None),
    client_id: int | None = Query(default=None),
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.view_team_reports)),
) -> list[TeamOverviewOut]:
    user = _actor(request)
    rows = await report_service.get_team_overview(
        session=session,
        actor_id=user.id,
        actor_role=user.role,
        from_date=from_date,
        to_date=to_date,
        scope=scope,
        employee_id=employee_id,
        project_id=project_id,
        client_id=client_id,
    )
    return [TeamOverviewOut.model_validate(row) for row in rows]


@router.get("/missing-timesheets", response_model=list[MissingTimesheetOut])
async def missing_timesheets_report(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    scope: str | None = Query(default=None),
    employee_id: int | None = Query(default=None),
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.view_team_reports)),
) -> list[MissingTimesheetOut]:
    user = _actor(request)
    rows = await report_service.get_missing_timesheets(
        session=session,
        actor_id=user.id,
        actor_role=user.role,
        from_date=from_date,
        to_date=to_date,
        scope=scope,
        employee_id=employee_id,
    )
    return [MissingTimesheetOut.model_validate(row) for row in rows]

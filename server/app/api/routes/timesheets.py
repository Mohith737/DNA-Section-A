from __future__ import annotations

import csv
from datetime import date, datetime
from io import StringIO
from typing import Any, cast

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.utils import to_model, to_models
from app.auth.models import UserPrincipal
from app.auth.permissions import ensure_permissions, require_permission
from app.core.exceptions import AppError
from app.core.roles import Permission, Role
from app.core.validators import (
    validate_description_no_leading_trailing_spaces,
    validate_work_date_not_future,
)
from app.db.models import TimesheetApproval, TimesheetStatus
from app.services import timesheets as timesheet_service

router = APIRouter()


class TimesheetEntryBase(BaseModel):
    """
    Base timesheet entry model with comprehensive validation.

    Demonstrates Pydantic validation best practices:
    - Field constraints for data integrity (gt, le, max_length, etc.)
    - Business rule validation (work_date not in future, minutes in valid range)
    - Custom validators for complex validation logic
    - Descriptive field documentation for API clarity
    """

    project_id: int | None = Field(default=None, gt=0, description="Project ID (must be positive)")
    activity_id: int | None = Field(
        default=None, gt=0, description="Activity ID (must be positive)"
    )
    work_date: date = Field(description="Date of work (cannot be in future)")
    minutes: int = Field(
        ge=1,
        le=1440,
        description="Duration in minutes (1-1440, i.e., 1 minute to 24 hours)",
    )
    description: str | None = Field(
        default=None,
        min_length=1,
        max_length=500,
        description="Optional work description (1-500 characters)",
    )

    @field_validator("work_date")
    @classmethod
    def validate_work_date(cls, v: date) -> date:
        """Ensure work date is not in the future."""
        return validate_work_date_not_future(v)

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str | None) -> str | None:
        """Ensure description is properly trimmed."""
        return validate_description_no_leading_trailing_spaces(v)

    @model_validator(mode="after")
    def validate_target(self) -> TimesheetEntryBase:
        if (self.project_id is None and self.activity_id is None) or (
            self.project_id is not None and self.activity_id is not None
        ):
            raise ValueError("Provide either project_id or activity_id")
        return self


class TimesheetEntryCreate(TimesheetEntryBase):
    pass


class TimesheetEntryUpdate(BaseModel):
    """Update model for timesheet entry with optional fields."""

    minutes: int | None = Field(
        default=None,
        ge=1,
        le=1440,
        description="Duration in minutes (1-1440)",
    )
    description: str | None = Field(
        default=None,
        min_length=1,
        max_length=500,
        description="Work description (1-500 characters)",
    )

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str | None) -> str | None:
        """Ensure description is properly trimmed."""
        return validate_description_no_leading_trailing_spaces(v)


class TimesheetEntryOut(TimesheetEntryBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int


class TimesheetWeekOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    week_start: date
    status: str


class BulkUploadRowFieldErrorOut(BaseModel):
    field: str
    message: str


class BulkUploadRowErrorOut(BaseModel):
    row_number: int = Field(description="CSV row number (header is row 1, data starts at row 2)")
    row: dict[str, str]
    errors: list[BulkUploadRowFieldErrorOut]


class TimesheetBulkUploadSuccessOut(BaseModel):
    created_count: int
    entries: list[TimesheetEntryOut]


class TimesheetBulkUploadValidationErrorOut(BaseModel):
    error: dict[str, str]
    file_errors: list[str]
    rows: list[BulkUploadRowErrorOut]


class ApprovalCommentIn(BaseModel):
    comment: str | None = Field(default=None, max_length=500)


class TimesheetApprovalOut(BaseModel):
    id: int
    action: str
    comment: str | None
    actor_id: int | None
    actor_name: str | None
    created_at: datetime
    from_status: str
    to_status: str


class TimesheetApprovalWeekOut(BaseModel):
    id: int
    user_id: int
    user_name: str
    user_email: str
    week_start: date
    status: str
    decision: str
    approvals: list[TimesheetApprovalOut]


def _manager_decision(week: Any) -> str:
    if week.status == TimesheetStatus.submitted.value:
        return "pending"
    if not week.approvals:
        return "draft"
    last_action = max(week.approvals, key=lambda approval: approval.created_at)
    if last_action.action in {"manager_reject", "hr_reject"}:
        return "rejected"
    if week.status in {
        TimesheetStatus.manager_approved.value,
        TimesheetStatus.hr_approved.value,
        TimesheetStatus.approved.value,
    }:
        return "approved"
    if week.status == TimesheetStatus.submitted.value:
        return "pending"
    return "draft"


def _hr_decision(week: Any) -> str:
    if week.status in {TimesheetStatus.submitted.value, TimesheetStatus.manager_approved.value}:
        return "pending"
    if not week.approvals and week.status != TimesheetStatus.submitted.value:
        return "draft"
    last_action = max(week.approvals, key=lambda approval: approval.created_at, default=None)
    if last_action and last_action.action == "hr_reject":
        return "rejected"
    if week.status in {TimesheetStatus.hr_approved.value, TimesheetStatus.approved.value}:
        return "approved"
    return "draft"


def _to_approval_out(approval: TimesheetApproval) -> TimesheetApprovalOut:
    return TimesheetApprovalOut(
        id=approval.id,
        action=approval.action,
        comment=approval.comment,
        actor_id=approval.actor_id,
        actor_name=approval.actor.full_name if approval.actor else None,
        created_at=approval.created_at,
        from_status=approval.from_status,
        to_status=approval.to_status,
    )


def _to_approval_week_out(week: Any, decision: str) -> TimesheetApprovalWeekOut:
    approvals_sorted = sorted(week.approvals, key=lambda approval: approval.created_at)
    return TimesheetApprovalWeekOut(
        id=week.id,
        user_id=week.user_id,
        user_name=week.user.full_name,
        user_email=week.user.email,
        week_start=week.week_start,
        status=week.status,
        decision=decision,
        approvals=[_to_approval_out(approval) for approval in approvals_sorted],
    )


@router.get("/entries", response_model=list[TimesheetEntryOut])
async def list_entries(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    session: AsyncSession = Depends(db_session),
) -> list[TimesheetEntryOut]:
    user = cast(UserPrincipal, request.state.user)
    entries = await timesheet_service.list_entries(session, user.id, from_date, to_date)
    return to_models(TimesheetEntryOut, entries)


@router.get("/entries/export")
async def export_entries(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    session: AsyncSession = Depends(db_session),
) -> Response:
    user = cast(UserPrincipal, request.state.user)
    rows = await timesheet_service.list_entries_for_export(session, user.id, from_date, to_date)

    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Date", "Type", "Name", "Hours", "Minutes", "Description", "Week Status"])
    for row in rows:
        hours = round(row.minutes / 60, 2)
        writer.writerow(
            [
                row.work_date.isoformat(),
                row.work_item_type,
                row.work_item_name,
                f"{hours:.2f}",
                row.minutes,
                row.description or "",
                row.week_status,
            ]
        )

    filename = f"timesheets_{from_date.isoformat()}_{to_date.isoformat()}.csv"
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/entries", response_model=TimesheetEntryOut)
async def create_entry(
    payload: TimesheetEntryCreate,
    request: Request,
    session: AsyncSession = Depends(db_session),
) -> TimesheetEntryOut:
    user = cast(UserPrincipal, request.state.user)
    entry = await timesheet_service.create_entry(
        session,
        user.id,
        payload.project_id,
        payload.activity_id,
        payload.work_date,
        payload.minutes,
        payload.description,
    )
    return to_model(TimesheetEntryOut, entry)


@router.post(
    "/entries/bulk-upload",
    response_model=TimesheetBulkUploadSuccessOut,
    responses={422: {"model": TimesheetBulkUploadValidationErrorOut}},
)
async def bulk_upload_entries(
    request: Request,
    file: UploadFile = File(
        ...,
        description=(
            "CSV upload. Required headers: project,date,hours,minutes. Optional: description. "
            "project supports numeric ID or name (trimmed, case-insensitive). "
            "Row numbers in errors are CSV row numbers with header as row 1."
        ),
    ),
    session: AsyncSession = Depends(db_session),
) -> TimesheetBulkUploadSuccessOut | JSONResponse:
    user = cast(UserPrincipal, request.state.user)
    csv_bytes = await file.read()
    result = await timesheet_service.bulk_create_entries_from_csv(session, user.id, csv_bytes)

    if result.has_errors:
        row_payload = [
            BulkUploadRowErrorOut(
                row_number=row_error.row_number,
                row=row_error.row,
                errors=[
                    BulkUploadRowFieldErrorOut(field=err.field, message=err.message)
                    for err in row_error.errors
                ],
            )
            for row_error in result.row_errors
        ]
        return JSONResponse(
            status_code=422,
            content=TimesheetBulkUploadValidationErrorOut(
                error={
                    "code": "bulk_validation_failed",
                    "message": "CSV validation failed",
                },
                file_errors=result.file_errors,
                rows=row_payload,
            ).model_dump(),
        )

    return TimesheetBulkUploadSuccessOut(
        created_count=len(result.created_entries),
        entries=to_models(TimesheetEntryOut, result.created_entries),
    )


@router.get("/entries/{entry_id}", response_model=TimesheetEntryOut)
async def get_entry(
    entry_id: int,
    request: Request,
    session: AsyncSession = Depends(db_session),
) -> TimesheetEntryOut:
    user = cast(UserPrincipal, request.state.user)
    entry = await timesheet_service.get_entry(session, user.id, entry_id)
    return to_model(TimesheetEntryOut, entry)


@router.patch("/entries/{entry_id}", response_model=TimesheetEntryOut)
async def update_entry(
    entry_id: int,
    payload: TimesheetEntryUpdate,
    request: Request,
    session: AsyncSession = Depends(db_session),
) -> TimesheetEntryOut:
    user = cast(UserPrincipal, request.state.user)
    entry = await timesheet_service.update_entry(
        session, user.id, entry_id, payload.minutes, payload.description
    )
    return to_model(TimesheetEntryOut, entry)


@router.delete("/entries/{entry_id}")
async def delete_entry(
    entry_id: int,
    request: Request,
    session: AsyncSession = Depends(db_session),
) -> dict[str, str]:
    user = cast(UserPrincipal, request.state.user)
    await timesheet_service.delete_entry(session, user.id, entry_id)
    return {"status": "deleted"}


@router.get("/weeks", response_model=list[TimesheetWeekOut])
async def list_weeks(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    user_id: int | None = Query(default=None),
    session: AsyncSession = Depends(db_session),
) -> list[TimesheetWeekOut]:
    user = cast(UserPrincipal, request.state.user)
    target_user_id = user.id
    if user_id is not None and user_id != user.id:
        ensure_permissions(user.role, [Permission.view_org_timesheets])
        target_user_id = user_id
    weeks = await timesheet_service.list_weeks(session, target_user_id, from_date, to_date)
    return to_models(TimesheetWeekOut, weeks)


@router.post("/weeks/{week_start}/submit", response_model=TimesheetWeekOut)
async def submit_week(
    week_start: date,
    request: Request,
    session: AsyncSession = Depends(db_session),
) -> TimesheetWeekOut:
    user = cast(UserPrincipal, request.state.user)
    week = await timesheet_service.submit_week(session, user.id, week_start)
    return to_model(TimesheetWeekOut, week)


@router.post("/weeks/{week_id}/approve", response_model=TimesheetWeekOut)
async def approve_week(
    week_id: int,
    request: Request,
    session: AsyncSession = Depends(db_session),
    _: UserPrincipal = Depends(require_permission(Permission.approve_timesheets)),
) -> TimesheetWeekOut:
    user = cast(UserPrincipal, request.state.user)
    if user.role == Role.manager.value:
        week = await timesheet_service.manager_approve_week(session, week_id, user.id, None)
    elif user.role in {Role.hr.value, Role.admin.value}:
        week = await timesheet_service.hr_approve_week(session, week_id, user.id, None)
    else:
        raise AppError("Forbidden", code="forbidden", status_code=403)
    if week.status != TimesheetStatus.approved:
        week.status = TimesheetStatus.approved
        await session.commit()
        await session.refresh(week)
    return to_model(TimesheetWeekOut, week)


@router.get("/approvals/manager", response_model=list[TimesheetApprovalWeekOut])
async def list_manager_approvals(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    session: AsyncSession = Depends(db_session),
    _: UserPrincipal = Depends(require_permission(Permission.approve_timesheets)),
) -> list[TimesheetApprovalWeekOut]:
    user = cast(UserPrincipal, request.state.user)
    if user.role not in {Role.manager.value, Role.admin.value}:
        return []
    weeks = await timesheet_service.list_manager_approval_weeks(
        session, user.id, from_date, to_date
    )
    approvals = [_to_approval_week_out(week, _manager_decision(week)) for week in weeks]
    return [week for week in approvals if week.decision != "draft"]


@router.get("/approvals/hr", response_model=list[TimesheetApprovalWeekOut])
async def list_hr_approvals(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    session: AsyncSession = Depends(db_session),
    _: UserPrincipal = Depends(require_permission(Permission.approve_timesheets)),
) -> list[TimesheetApprovalWeekOut]:
    user = cast(UserPrincipal, request.state.user)
    if user.role not in {Role.hr.value, Role.admin.value}:
        return []
    weeks = await timesheet_service.list_hr_approval_weeks(session, from_date, to_date)
    approvals = [_to_approval_week_out(week, _hr_decision(week)) for week in weeks]
    return [week for week in approvals if week.decision != "draft"]


@router.post("/weeks/{week_id}/manager-approve", response_model=TimesheetWeekOut)
async def manager_approve(
    week_id: int,
    payload: ApprovalCommentIn,
    request: Request,
    session: AsyncSession = Depends(db_session),
    _: UserPrincipal = Depends(require_permission(Permission.approve_timesheets)),
) -> TimesheetWeekOut:
    user = cast(UserPrincipal, request.state.user)
    week = await timesheet_service.manager_approve_week(session, week_id, user.id, payload.comment)
    return to_model(TimesheetWeekOut, week)


@router.post("/weeks/{week_id}/manager-reject", response_model=TimesheetWeekOut)
async def manager_reject(
    week_id: int,
    payload: ApprovalCommentIn,
    request: Request,
    session: AsyncSession = Depends(db_session),
    _: UserPrincipal = Depends(require_permission(Permission.approve_timesheets)),
) -> TimesheetWeekOut:
    user = cast(UserPrincipal, request.state.user)
    week = await timesheet_service.manager_reject_week(session, week_id, user.id, payload.comment)
    return to_model(TimesheetWeekOut, week)


@router.post("/weeks/{week_id}/hr-approve", response_model=TimesheetWeekOut)
async def hr_approve(
    week_id: int,
    payload: ApprovalCommentIn,
    request: Request,
    session: AsyncSession = Depends(db_session),
    _: UserPrincipal = Depends(require_permission(Permission.approve_timesheets)),
) -> TimesheetWeekOut:
    user = cast(UserPrincipal, request.state.user)
    week = await timesheet_service.hr_approve_week(session, week_id, user.id, payload.comment)
    return to_model(TimesheetWeekOut, week)


@router.post("/weeks/{week_id}/hr-reject", response_model=TimesheetWeekOut)
async def hr_reject(
    week_id: int,
    payload: ApprovalCommentIn,
    request: Request,
    session: AsyncSession = Depends(db_session),
    _: UserPrincipal = Depends(require_permission(Permission.approve_timesheets)),
) -> TimesheetWeekOut:
    user = cast(UserPrincipal, request.state.user)
    week = await timesheet_service.hr_reject_week(session, week_id, user.id, payload.comment)
    return to_model(TimesheetWeekOut, week)

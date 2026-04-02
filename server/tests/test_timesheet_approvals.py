from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.roles import Role
from app.db.models import TimesheetApproval, TimesheetStatus, User
from app.services import timesheets as timesheet_service


async def _create_user(
    session: AsyncSession, email: str, role: Role, manager_id: int | None = None
) -> User:
    existing = await session.execute(select(User).where(User.email == email))
    user = existing.scalar_one_or_none()
    if user:
        return user
    new_user = User(
        email=email,
        full_name=email.split("@")[0].title(),
        role=role.value,
        manager_id=manager_id,
        is_active=True,
        auth_provider="google",
    )
    session.add(new_user)
    await session.commit()
    await session.refresh(new_user)
    return new_user


@pytest.mark.asyncio
async def test_manager_hr_approval_flow(db_session: AsyncSession) -> None:
    manager = await _create_user(db_session, "manager@dna.example.com", Role.manager)
    employee = await _create_user(
        db_session, "employee@dna.example.com", Role.employee, manager_id=manager.id
    )
    hr = await _create_user(db_session, "hr@dna.example.com", Role.hr)

    week_start = date(2026, 2, 10)
    week = await timesheet_service.submit_week(db_session, employee.id, week_start)
    assert week.status == TimesheetStatus.submitted

    week = await timesheet_service.manager_approve_week(db_session, week.id, manager.id, None)
    assert week.status == TimesheetStatus.manager_approved

    week = await timesheet_service.hr_approve_week(db_session, week.id, hr.id, "Looks good")
    assert week.status == TimesheetStatus.hr_approved

    approvals = await db_session.execute(
        TimesheetApproval.__table__.select().where(TimesheetApproval.week_id == week.id)
    )
    rows = approvals.fetchall()
    assert len(rows) == 3


@pytest.mark.asyncio
async def test_manager_rejects_to_draft(db_session: AsyncSession) -> None:
    manager = await _create_user(db_session, "manager2@dna.example.com", Role.manager)
    employee = await _create_user(
        db_session, "employee2@dna.example.com", Role.employee, manager_id=manager.id
    )

    week_start = date(2026, 2, 10)
    week = await timesheet_service.submit_week(db_session, employee.id, week_start)
    week = await timesheet_service.manager_reject_week(db_session, week.id, manager.id, "Fix it")
    assert week.status == TimesheetStatus.draft


@pytest.mark.asyncio
async def test_hr_approves_without_manager(db_session: AsyncSession) -> None:
    hr = await _create_user(db_session, "hr2@dna.example.com", Role.hr)
    employee = await _create_user(db_session, "solo@dna.example.com", Role.employee)

    week_start = date(2026, 2, 10)
    week = await timesheet_service.submit_week(db_session, employee.id, week_start)
    week = await timesheet_service.hr_approve_week(db_session, week.id, hr.id, None)
    assert week.status == TimesheetStatus.hr_approved


@pytest.mark.asyncio
async def test_manager_approval_list_filters_direct_reports(db_session: AsyncSession) -> None:
    manager = await _create_user(db_session, "mgr@dna.example.com", Role.manager)
    other_manager = await _create_user(db_session, "mgr2@dna.example.com", Role.manager)
    employee = await _create_user(
        db_session, "report@dna.example.com", Role.employee, manager_id=manager.id
    )
    outsider = await _create_user(
        db_session, "outsider@dna.example.com", Role.employee, manager_id=other_manager.id
    )

    week_start = date(2026, 2, 10)
    await timesheet_service.submit_week(db_session, employee.id, week_start)
    await timesheet_service.submit_week(db_session, outsider.id, week_start)

    weeks = await timesheet_service.list_manager_approval_weeks(
        db_session, manager.id, week_start, week_start
    )
    assert {week.user_id for week in weeks} == {employee.id}

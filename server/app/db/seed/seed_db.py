from __future__ import annotations

import asyncio
import json
from datetime import date
from pathlib import Path
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.passwords import hash_password
from app.core.roles import Role
from app.db.models import Activity, Client, Holiday, Project, TimesheetEntry, User
from app.db.session import get_sessionmaker

DATA_DIR = Path(__file__).parent / "data"


def _load_json(name: str) -> list[dict[str, Any]]:
    data = json.loads((DATA_DIR / name).read_text())
    return cast(list[dict[str, Any]], data)


async def seed_users(session: AsyncSession) -> None:
    for row in _load_json("users.json"):
        result = await session.execute(select(User).where(User.email == row["email"]))
        user = result.scalar_one_or_none()
        if user is None:
            user = User(
                email=row["email"],
                full_name=row["full_name"],
                oauth_sub=row.get("oauth_sub", row["email"]),
                auth_provider=row.get("auth_provider", "google"),
                is_active=row.get("is_active", True),
                role=row.get("role", "employee"),
            )
            session.add(user)
    await session.commit()

    admin_email = "admin@think41.com"
    result = await session.execute(select(User).where(User.email == admin_email))
    admin = result.scalar_one_or_none()
    if admin is None:
        admin = User(
            email=admin_email,
            full_name="Admin User",
            auth_provider="password",
            oauth_sub=None,
            is_active=True,
            role=Role.admin.value,
            password_hash=hash_password("1234"),
        )
        session.add(admin)
    else:
        admin.full_name = "Admin User"
        admin.auth_provider = "password"
        admin.oauth_sub = None
        admin.is_active = True
        admin.role = Role.admin.value
        admin.password_hash = hash_password("1234")
    await session.commit()


async def seed_clients(session: AsyncSession) -> None:
    for row in _load_json("clients.json"):
        result = await session.execute(select(Client).where(Client.name == row["name"]))
        client = result.scalar_one_or_none()
        if client is None:
            client = Client(name=row["name"], is_active=row.get("is_active", True))
            session.add(client)
    await session.commit()


async def seed_projects(session: AsyncSession) -> None:
    for row in _load_json("projects.json"):
        result = await session.execute(
            select(Project).where(
                Project.client_id == row["client_id"], Project.name == row["name"]
            )
        )
        project = result.scalar_one_or_none()
        if project is None:
            project = Project(
                client_id=row["client_id"],
                name=row["name"],
                is_active=row.get("is_active", True),
            )
            session.add(project)
    await session.commit()


async def seed_activities(session: AsyncSession) -> None:
    for row in _load_json("activities.json"):
        result = await session.execute(select(Activity).where(Activity.name == row["name"]))
        activity = result.scalar_one_or_none()
        if activity is None:
            activity = Activity(name=row["name"], is_active=row.get("is_active", True))
            session.add(activity)
    await session.commit()


async def seed_entries(session: AsyncSession) -> None:
    for row in _load_json("timesheet_entries.json"):
        work_date = date.fromisoformat(row["work_date"])
        project_id = row.get("project_id")
        activity_id = row.get("activity_id")
        if (project_id is None and activity_id is None) or (
            project_id is not None and activity_id is not None
        ):
            raise ValueError(
                "Timesheet entry must include exactly one of project_id or activity_id"
            )
        result = await session.execute(
            select(TimesheetEntry).where(
                TimesheetEntry.user_id == row["user_id"],
                TimesheetEntry.project_id == project_id,
                TimesheetEntry.activity_id == activity_id,
                TimesheetEntry.work_date == work_date,
                TimesheetEntry.minutes == row["minutes"],
                TimesheetEntry.description == row.get("description"),
            )
        )
        entry = result.scalar_one_or_none()
        if entry is None:
            entry = TimesheetEntry(
                user_id=row["user_id"],
                project_id=project_id,
                activity_id=activity_id,
                work_date=work_date,
                minutes=row["minutes"],
                description=row.get("description"),
            )
            session.add(entry)
    await session.commit()


async def seed_holidays(session: AsyncSession) -> None:
    for row in _load_json("holidays.json"):
        holiday_date = date.fromisoformat(row["date"])
        result = await session.execute(
            select(Holiday).where(
                Holiday.date == holiday_date,
                Holiday.name == row["name"],
            )
        )
        holiday = result.scalar_one_or_none()
        if holiday is None:
            holiday = Holiday(name=row["name"], date=holiday_date)
            session.add(holiday)
    await session.commit()


async def seed_all(session: AsyncSession) -> None:
    await seed_users(session)
    await seed_clients(session)
    await seed_projects(session)
    await seed_activities(session)
    await seed_entries(session)
    await seed_holidays(session)


async def main() -> None:
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session:
        await seed_all(session)


if __name__ == "__main__":
    asyncio.run(main())

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Activity
from app.services.utils import require_found


async def list_activities(session: AsyncSession) -> list[Activity]:
    result = await session.execute(select(Activity))
    return list(result.scalars().all())


async def get_activity(session: AsyncSession, activity_id: int) -> Activity:
    activity = await session.get(Activity, activity_id)
    return require_found(activity, "Activity not found")


async def create_activity(session: AsyncSession, name: str, is_active: bool) -> Activity:
    activity = Activity(name=name, is_active=is_active)
    session.add(activity)
    await session.commit()
    await session.refresh(activity)
    return activity


async def update_activity(
    session: AsyncSession, activity_id: int, name: str | None, is_active: bool | None
) -> Activity:
    activity = await get_activity(session, activity_id)
    if name is not None:
        activity.name = name
    if is_active is not None:
        activity.is_active = is_active
    await session.commit()
    await session.refresh(activity)
    return activity

from __future__ import annotations

from datetime import date

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Holiday
from app.services.utils import require_found


async def list_holidays(session: AsyncSession, year: int | None) -> list[Holiday]:
    query = select(Holiday)
    if year is not None:
        start = date(year, 1, 1)
        end = date(year, 12, 31)
        query = query.where(and_(Holiday.date >= start, Holiday.date <= end))
    result = await session.execute(query.order_by(Holiday.date.asc()))
    return list(result.scalars().all())


async def get_holiday(session: AsyncSession, holiday_id: int) -> Holiday:
    holiday = await session.get(Holiday, holiday_id)
    return require_found(holiday, "Holiday not found")


async def create_holiday(session: AsyncSession, name: str, holiday_date: date) -> Holiday:
    holiday = Holiday(name=name, date=holiday_date)
    session.add(holiday)
    await session.commit()
    await session.refresh(holiday)
    return holiday


async def update_holiday(
    session: AsyncSession, holiday_id: int, name: str, holiday_date: date
) -> Holiday:
    holiday = await get_holiday(session, holiday_id)
    holiday.name = name
    holiday.date = holiday_date
    await session.commit()
    await session.refresh(holiday)
    return holiday


async def delete_holiday(session: AsyncSession, holiday_id: int) -> None:
    holiday = await get_holiday(session, holiday_id)
    await session.delete(holiday)
    await session.commit()

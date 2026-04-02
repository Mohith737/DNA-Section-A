from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services import holidays as holiday_service


@pytest.mark.asyncio
async def test_holiday_crud_and_filtering(db_session: AsyncSession) -> None:
    holiday = await holiday_service.create_holiday(db_session, "New Year's Day", date(2026, 1, 1))
    assert holiday.id is not None

    holidays = await holiday_service.list_holidays(db_session, None)
    assert len(holidays) == 1

    filtered = await holiday_service.list_holidays(db_session, 2026)
    assert len(filtered) == 1

    updated = await holiday_service.update_holiday(
        db_session, holiday.id, "New Year's Day (Observed)", date(2026, 1, 2)
    )
    assert updated.name == "New Year's Day (Observed)"
    assert updated.date == date(2026, 1, 2)

    await holiday_service.delete_holiday(db_session, holiday.id)
    remaining = await holiday_service.list_holidays(db_session, None)
    assert remaining == []

from __future__ import annotations

from datetime import date as dt_date

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.utils import to_model, to_models
from app.auth.permissions import require_permission
from app.core.roles import Permission
from app.services import holidays as holiday_service

router = APIRouter()


class HolidayBase(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=200,
        description="Holiday name (1-200 characters)",
    )
    date: dt_date = Field(description="Holiday date")


class HolidayCreate(HolidayBase):
    pass


class HolidayUpdate(HolidayBase):
    pass


class HolidayOut(HolidayBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


@router.get("", response_model=list[HolidayOut])
async def list_holidays(
    year: int | None = Query(default=None, ge=1900, le=2100),
    session: AsyncSession = Depends(db_session),
) -> list[HolidayOut]:
    holidays = await holiday_service.list_holidays(session, year)
    return to_models(HolidayOut, holidays)


@router.post("", response_model=HolidayOut)
async def create_holiday(
    payload: HolidayCreate,
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.manage_holidays)),
) -> HolidayOut:
    holiday = await holiday_service.create_holiday(session, payload.name, payload.date)
    return to_model(HolidayOut, holiday)


@router.put("/{holiday_id}", response_model=HolidayOut)
async def update_holiday(
    holiday_id: int,
    payload: HolidayUpdate,
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.manage_holidays)),
) -> HolidayOut:
    holiday = await holiday_service.update_holiday(session, holiday_id, payload.name, payload.date)
    return to_model(HolidayOut, holiday)


@router.delete("/{holiday_id}")
async def delete_holiday(
    holiday_id: int,
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.manage_holidays)),
) -> dict[str, str]:
    await holiday_service.delete_holiday(session, holiday_id)
    return {"status": "deleted"}

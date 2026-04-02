from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.utils import to_model, to_models
from app.auth.permissions import require_permission
from app.core.roles import Permission
from app.services import activities as activity_service

router = APIRouter()


class ActivityBase(BaseModel):
    """Activity model with field validation."""

    name: str = Field(
        min_length=1,
        max_length=200,
        description="Activity name (1-200 characters)",
    )
    is_active: bool = Field(default=True, description="Whether activity is active")


class ActivityCreate(ActivityBase):
    """Create a new activity."""

    pass


class ActivityUpdate(BaseModel):
    """Update activity with optional fields."""

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
        description="Activity name (1-200 characters)",
    )
    is_active: bool | None = Field(default=None, description="Whether activity is active")


class ActivityOut(ActivityBase):
    """Activity response model."""

    model_config = ConfigDict(from_attributes=True)
    id: int


@router.get("", response_model=list[ActivityOut])
async def list_activities(session: AsyncSession = Depends(db_session)) -> list[ActivityOut]:
    activities = await activity_service.list_activities(session)
    return to_models(ActivityOut, activities)


@router.post("", response_model=ActivityOut)
async def create_activity(
    payload: ActivityCreate,
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.manage_activities)),
) -> ActivityOut:
    activity = await activity_service.create_activity(session, payload.name, payload.is_active)
    return to_model(ActivityOut, activity)


@router.get("/{activity_id}", response_model=ActivityOut)
async def get_activity(
    activity_id: int, session: AsyncSession = Depends(db_session)
) -> ActivityOut:
    activity = await activity_service.get_activity(session, activity_id)
    return to_model(ActivityOut, activity)


@router.patch("/{activity_id}", response_model=ActivityOut)
async def update_activity(
    activity_id: int,
    payload: ActivityUpdate,
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.manage_activities)),
) -> ActivityOut:
    activity = await activity_service.update_activity(
        session, activity_id, payload.name, payload.is_active
    )
    return to_model(ActivityOut, activity)

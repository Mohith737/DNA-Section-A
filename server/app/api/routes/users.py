from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.utils import to_model, to_models
from app.auth.deps import require_user
from app.auth.models import UserPrincipal
from app.auth.permissions import require_permission
from app.core.roles import Permission, Role
from app.services import users as user_service

router = APIRouter()


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    full_name: str
    is_active: bool
    role: str
    manager_id: int | None = None


class UserBase(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=200)
    role: Role = Field(default=Role.employee)
    is_active: bool = Field(default=True)
    manager_id: int | None = Field(default=None, description="Manager user ID")


class UserCreate(UserBase):
    pass


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    role: Role | None = None
    is_active: bool | None = None
    manager_id: int | None = None


@router.get("", response_model=list[UserOut])
async def list_users(
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.manage_users)),
) -> list[UserOut]:
    users = await user_service.list_users(session)
    return to_models(UserOut, users)


@router.get("/team", response_model=list[UserOut])
async def list_team_users(
    request: Request,
    session: AsyncSession = Depends(db_session),
    _: UserPrincipal = Depends(require_user),
) -> list[UserOut]:
    user = request.state.user
    if user.role not in {Role.manager.value, Role.admin.value}:
        return []
    users = await user_service.list_direct_reports(session, user.id)
    return to_models(UserOut, users)


@router.post("", response_model=UserOut)
async def create_user(
    payload: UserCreate,
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.manage_users)),
) -> UserOut:
    user = await user_service.create_user(
        session,
        str(payload.email),
        payload.full_name,
        payload.role,
        payload.is_active,
        payload.manager_id,
    )
    return to_model(UserOut, user)


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(
    user_id: int,
    payload: UserUpdate,
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.manage_users)),
) -> UserOut:
    user = await user_service.update_user(
        session,
        user_id,
        str(payload.email) if payload.email is not None else None,
        payload.full_name,
        payload.role,
        payload.is_active,
        payload.manager_id,
        "manager_id" in payload.model_fields_set,
    )
    return to_model(UserOut, user)

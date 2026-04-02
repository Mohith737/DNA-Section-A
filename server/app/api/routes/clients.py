from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.utils import to_model, to_models
from app.auth.permissions import require_permission
from app.core.roles import Permission
from app.services import clients as client_service

router = APIRouter()


class ClientBase(BaseModel):
    """Client model with field validation."""

    name: str = Field(
        min_length=1,
        max_length=200,
        description="Client name (1-200 characters)",
    )
    is_active: bool = Field(default=True, description="Whether client is active")


class ClientCreate(ClientBase):
    """Create a new client."""

    pass


class ClientUpdate(BaseModel):
    """Update client with optional fields."""

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
        description="Client name (1-200 characters)",
    )
    is_active: bool | None = Field(default=None, description="Whether client is active")


class ClientOut(ClientBase):
    """Client response model."""

    model_config = ConfigDict(from_attributes=True)
    id: int


@router.get("", response_model=list[ClientOut])
async def list_clients(session: AsyncSession = Depends(db_session)) -> list[ClientOut]:
    clients = await client_service.list_clients(session)
    return to_models(ClientOut, clients)


@router.post("", response_model=ClientOut)
async def create_client(
    payload: ClientCreate,
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.manage_clients)),
) -> ClientOut:
    client = await client_service.create_client(session, payload.name, payload.is_active)
    return to_model(ClientOut, client)


@router.get("/{client_id}", response_model=ClientOut)
async def get_client(client_id: int, session: AsyncSession = Depends(db_session)) -> ClientOut:
    client = await client_service.get_client(session, client_id)
    return to_model(ClientOut, client)


@router.patch("/{client_id}", response_model=ClientOut)
async def update_client(
    client_id: int,
    payload: ClientUpdate,
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.manage_clients)),
) -> ClientOut:
    client = await client_service.update_client(session, client_id, payload.name, payload.is_active)
    return to_model(ClientOut, client)

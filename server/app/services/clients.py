from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Client
from app.services.utils import require_found


async def list_clients(session: AsyncSession) -> list[Client]:
    result = await session.execute(select(Client))
    return list(result.scalars().all())


async def get_client(session: AsyncSession, client_id: int) -> Client:
    client = await session.get(Client, client_id)
    return require_found(client, "Client not found")


async def create_client(session: AsyncSession, name: str, is_active: bool) -> Client:
    client = Client(name=name, is_active=is_active)
    session.add(client)
    await session.commit()
    await session.refresh(client)
    return client


async def update_client(
    session: AsyncSession, client_id: int, name: str | None, is_active: bool | None
) -> Client:
    client = await get_client(session, client_id)
    if name is not None:
        client.name = name
    if is_active is not None:
        client.is_active = is_active
    await session.commit()
    await session.refresh(client)
    return client

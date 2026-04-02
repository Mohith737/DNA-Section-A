from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.core.roles import Role
from app.db.models import User
from app.services.utils import require_found


async def list_users_by_domain(session: AsyncSession, domain: str) -> list[User]:
    normalized = domain.strip().lower()
    if not normalized:
        return []
    pattern = f"%@{normalized}"
    result = await session.execute(select(User).where(func.lower(User.email).like(pattern)))
    return list(result.scalars().all())


async def list_users(session: AsyncSession) -> list[User]:
    result = await session.execute(select(User))
    return list(result.scalars().all())


async def list_direct_reports(session: AsyncSession, manager_id: int) -> list[User]:
    result = await session.execute(select(User).where(User.manager_id == manager_id))
    return list(result.scalars().all())


async def create_user(
    session: AsyncSession,
    email: str,
    full_name: str,
    role: Role,
    is_active: bool,
    manager_id: int | None = None,
) -> User:
    if manager_id is not None:
        manager = await session.get(User, manager_id)
        require_found(manager, "Manager not found")
    user = User(
        email=email,
        full_name=full_name,
        role=role.value,
        is_active=is_active,
        manager_id=manager_id,
        auth_provider="google",
        oauth_sub=None,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def update_user(
    session: AsyncSession,
    user_id: int,
    email: str | None,
    full_name: str | None,
    role: Role | None,
    is_active: bool | None,
    manager_id: int | None,
    manager_id_set: bool,
) -> User:
    user = await session.get(User, user_id)
    user = require_found(user, "User not found")
    if email is not None:
        user.email = email
    if full_name is not None:
        user.full_name = full_name
    if role is not None:
        user.role = role.value
    if is_active is not None:
        user.is_active = is_active
    if manager_id_set:
        if manager_id is not None:
            if manager_id == user_id:
                raise AppError("User cannot be their own manager", code="invalid_manager")
            manager = await session.get(User, manager_id)
            manager = require_found(manager, "Manager not found")
            user.manager_id = manager.id
        else:
            user.manager_id = None
    await session.commit()
    await session.refresh(user)
    return user

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.passwords import hash_password, verify_password
from app.core.exceptions import AppError
from app.core.roles import Role
from app.db.models import User

DEMO_ADMIN_EMAIL = "admin@think41.com"
DEMO_ADMIN_PASSWORD = "1234"


async def get_or_create_oauth_user(
    session: AsyncSession, email: str, full_name: str, oauth_sub: str
) -> User:
    result = await session.execute(select(User).where(User.oauth_sub == oauth_sub))
    user = result.scalar_one_or_none()
    if user:
        if not user.is_active:
            raise AppError("User is inactive", code="inactive_user", status_code=403)
        return user

    # fallback to email match
    result = await session.execute(select(User).where(User.email == email))
    existing = result.scalar_one_or_none()
    if existing:
        existing.oauth_sub = oauth_sub
        existing.auth_provider = "google"
        await session.commit()
        await session.refresh(existing)
        return existing

    user = User(
        email=email,
        full_name=full_name,
        oauth_sub=oauth_sub,
        auth_provider="google",
        role=Role.employee.value,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def get_or_create_email_user(
    session: AsyncSession,
    email: str,
    full_name: str | None = None,
) -> User:
    result = await session.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if user:
        if not user.is_active:
            raise AppError("User is inactive", code="inactive_user", status_code=403)
        if full_name and user.full_name != full_name:
            user.full_name = full_name
            await session.commit()
            await session.refresh(user)
        return user

    user = User(
        email=email,
        full_name=full_name or email.split("@")[0].title(),
        auth_provider="google",
        oauth_sub=None,
        is_active=True,
        role=Role.employee.value,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def authenticate_admin_password(session: AsyncSession, email: str, password: str) -> User:
    normalized_email = email.strip().lower()
    if normalized_email == DEMO_ADMIN_EMAIL and password == DEMO_ADMIN_PASSWORD:
        return await _ensure_demo_admin_user(session)

    result = await session.execute(select(User).where(User.email == normalized_email))
    user = result.scalar_one_or_none()
    if user is None:
        raise AppError("Invalid credentials", code="invalid_credentials", status_code=401)
    if not user.is_active:
        raise AppError("User is inactive", code="inactive_user", status_code=403)
    if user.role != Role.admin.value:
        raise AppError("Forbidden", code="forbidden", status_code=403)
    if not user.password_hash:
        raise AppError("Invalid credentials", code="invalid_credentials", status_code=401)
    if not verify_password(password, user.password_hash):
        raise AppError("Invalid credentials", code="invalid_credentials", status_code=401)
    return user


async def _ensure_demo_admin_user(session: AsyncSession) -> User:
    result = await session.execute(select(User).where(User.email == DEMO_ADMIN_EMAIL))
    user = result.scalar_one_or_none()
    password_hash = hash_password(DEMO_ADMIN_PASSWORD)

    if user is None:
        user = User(
            email=DEMO_ADMIN_EMAIL,
            full_name="Admin User",
            auth_provider="password",
            oauth_sub=None,
            password_hash=password_hash,
            is_active=True,
            role=Role.admin.value,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    user.full_name = user.full_name or "Admin User"
    user.auth_provider = "password"
    user.oauth_sub = None
    user.password_hash = password_hash
    user.is_active = True
    user.role = Role.admin.value
    await session.commit()
    await session.refresh(user)
    return user


async def set_user_password(session: AsyncSession, user: User, password: str) -> User:
    user.password_hash = hash_password(password)
    await session.commit()
    await session.refresh(user)
    return user

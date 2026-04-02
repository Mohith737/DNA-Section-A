from __future__ import annotations

import asyncio
import os
import sys
from collections.abc import AsyncGenerator, Callable, Generator
from pathlib import Path
from typing import Any, cast

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext import asyncio as sa_async
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker as _sessionmaker

AsyncSessionMaker = Callable[..., Any]


def _fallback_sessionmaker(*args: Any, **kwargs: Any) -> Any:
    return _sessionmaker(*args, class_=AsyncSession, **kwargs)


async_sessionmaker: AsyncSessionMaker = cast(
    AsyncSessionMaker,
    getattr(sa_async, "async_sessionmaker", _fallback_sessionmaker),
)


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app


@pytest.fixture(scope="session", autouse=True)
def _set_test_env() -> None:
    os.environ["ENV"] = "test"
    os.environ["ALLOW_IMPERSONATE"] = "true"
    os.environ["TEST_USER_DOMAIN"] = "dna.example.com"
    from tests.admin_jwt import TEST_ADMIN_KID, admin_public_key_b64

    os.environ["ADMIN_JWT_PUBLIC_KEYS"] = (
        f'[{{"kid":"{TEST_ADMIN_KID}","key":"{admin_public_key_b64()}"}}]'
    )
    # clear cached settings so tests pick up env vars
    from app.core.config import get_settings

    get_settings.cache_clear()


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def async_engine() -> AsyncGenerator[AsyncEngine, None]:
    engine = create_async_engine("sqlite+aiosqlite:///./test.db", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture()
async def db_session(async_engine: AsyncEngine) -> AsyncGenerator[AsyncSession, None]:
    sessionmaker = async_sessionmaker(async_engine, expire_on_commit=False)
    async with sessionmaker() as session:
        yield session


@pytest.fixture()
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    app = create_app()

    async def _override() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db_session] = _override
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

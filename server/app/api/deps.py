from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.db import get_db_session


async def db_session(session: AsyncSession = Depends(get_db_session)) -> AsyncSession:
    return session

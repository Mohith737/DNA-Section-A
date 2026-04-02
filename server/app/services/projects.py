from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Project
from app.services.utils import require_found


async def list_projects(session: AsyncSession, client_id: int | None = None) -> list[Project]:
    stmt = select(Project)
    if client_id is not None:
        stmt = stmt.where(Project.client_id == client_id)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_project(session: AsyncSession, project_id: int) -> Project:
    project = await session.get(Project, project_id)
    return require_found(project, "Project not found")


async def create_project(
    session: AsyncSession, client_id: int, name: str, is_active: bool
) -> Project:
    project = Project(client_id=client_id, name=name, is_active=is_active)
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return project


async def update_project(
    session: AsyncSession, project_id: int, name: str | None, is_active: bool | None
) -> Project:
    project = await get_project(session, project_id)
    if name is not None:
        project.name = name
    if is_active is not None:
        project.is_active = is_active
    await session.commit()
    await session.refresh(project)
    return project

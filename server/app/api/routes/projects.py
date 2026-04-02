from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.api.utils import to_model, to_models
from app.auth.permissions import require_permission
from app.core.roles import Permission
from app.services import projects as project_service

router = APIRouter()


class ProjectBase(BaseModel):
    """Project model with field validation."""

    client_id: int = Field(gt=0, description="Client ID (must be positive)")
    name: str = Field(
        min_length=1,
        max_length=200,
        description="Project name (1-200 characters)",
    )
    is_active: bool = Field(default=True, description="Whether project is active")


class ProjectCreate(ProjectBase):
    """Create a new project."""

    pass


class ProjectUpdate(BaseModel):
    """Update project with optional fields."""

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
        description="Project name (1-200 characters)",
    )
    is_active: bool | None = Field(default=None, description="Whether project is active")


class ProjectOut(ProjectBase):
    """Project response model."""

    model_config = ConfigDict(from_attributes=True)
    id: int


@router.get("", response_model=list[ProjectOut])
async def list_projects(
    client_id: int | None = Query(default=None),
    session: AsyncSession = Depends(db_session),
) -> list[ProjectOut]:
    projects = await project_service.list_projects(session, client_id)
    return to_models(ProjectOut, projects)


@router.post("", response_model=ProjectOut)
async def create_project(
    payload: ProjectCreate,
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.manage_projects)),
) -> ProjectOut:
    project = await project_service.create_project(
        session, payload.client_id, payload.name, payload.is_active
    )
    return to_model(ProjectOut, project)


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(project_id: int, session: AsyncSession = Depends(db_session)) -> ProjectOut:
    project = await project_service.get_project(session, project_id)
    return to_model(ProjectOut, project)


@router.patch("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: int,
    payload: ProjectUpdate,
    session: AsyncSession = Depends(db_session),
    _: object = Depends(require_permission(Permission.manage_projects)),
) -> ProjectOut:
    project = await project_service.update_project(
        session, project_id, payload.name, payload.is_active
    )
    return to_model(ProjectOut, project)

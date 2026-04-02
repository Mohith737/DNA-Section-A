from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable

from fastapi import Depends

from app.auth.deps import require_user
from app.auth.models import UserPrincipal
from app.core.exceptions import AppError
from app.core.roles import Permission, Role

ROLE_PERMISSIONS: dict[Role, set[Permission]] = {
    Role.employee: set(),
    Role.manager: {
        Permission.approve_timesheets,
        Permission.view_team_reports,
        Permission.view_org_timesheets,
    },
    Role.hr: {
        Permission.approve_timesheets,
        Permission.view_org_timesheets,
        Permission.view_org_reports,
    },
    Role.admin: {
        Permission.manage_clients,
        Permission.manage_projects,
        Permission.manage_activities,
        Permission.manage_users,
        Permission.manage_holidays,
        Permission.approve_timesheets,
        Permission.view_team_reports,
        Permission.view_org_timesheets,
        Permission.view_org_reports,
    },
}


def has_permission(role: Role, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, set())


def ensure_permissions(role: Role, permissions: Iterable[Permission]) -> None:
    for permission in permissions:
        if not has_permission(role, permission):
            raise AppError("Forbidden", code="forbidden", status_code=403)


def require_permission(permission: Permission) -> Callable[..., Awaitable[UserPrincipal]]:
    async def _dependency(user: UserPrincipal = Depends(require_user)) -> UserPrincipal:
        if not has_permission(user.role, permission):
            raise AppError("Forbidden", code="forbidden", status_code=403)
        return user

    return _dependency

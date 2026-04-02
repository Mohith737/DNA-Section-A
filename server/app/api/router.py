from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.routes import (
    activities,
    admin,
    auth,
    clients,
    health,
    holidays,
    projects,
    reports,
    timesheets,
    users,
)
from app.auth.deps import require_user

public_router = APIRouter()
public_router.include_router(health.router)
public_router.include_router(auth.router)

api_router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_user)])
api_router.include_router(clients.router, prefix="/clients", tags=["clients"])
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(activities.router, prefix="/activities", tags=["activities"])
api_router.include_router(timesheets.router, prefix="/timesheets", tags=["timesheets"])
api_router.include_router(holidays.router, prefix="/holidays", tags=["holidays"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])

root_router = APIRouter()
root_router.include_router(public_router)
root_router.include_router(admin.router)
root_router.include_router(api_router)

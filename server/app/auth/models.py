from __future__ import annotations

from pydantic import BaseModel

from app.core.roles import Role


class UserPrincipal(BaseModel):
    id: int
    email: str
    full_name: str
    role: Role

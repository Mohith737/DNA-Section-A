from __future__ import annotations

from fastapi import Request

from app.auth.models import UserPrincipal
from app.auth.session import read_session
from app.core.config import get_settings
from app.core.exceptions import AppError


async def optional_user(request: Request) -> UserPrincipal | None:
    """
    Return the current user if a valid session exists, otherwise None.
    """
    session_data = read_session(request)
    if session_data is None:
        return None
    request.state.user = session_data.user
    return session_data.user


async def require_user(
    request: Request,
) -> UserPrincipal:
    session_data = read_session(request)
    if session_data is None:
        raise AppError("Not authenticated", code="not_authenticated", status_code=401)
    # CSRF check for state-changing requests only
    if request.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
        csrf_header = request.headers.get(get_settings().csrf_header)
        if csrf_header is None or csrf_header != session_data.csrf_token:
            raise AppError("CSRF validation failed", code="csrf_failed", status_code=403)
    request.state.user = session_data.user
    return session_data.user

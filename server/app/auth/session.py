from __future__ import annotations

from dataclasses import dataclass
from secrets import token_urlsafe

from fastapi import Request, Response
from loguru import logger

from app.auth.models import UserPrincipal
from app.core.config import get_settings
from app.core.roles import Role


@dataclass
class SessionData:
    user: UserPrincipal
    csrf_token: str


def issue_session(request: Request, principal: UserPrincipal) -> SessionData:
    csrf_token = token_urlsafe(32)
    request.session["user"] = principal.model_dump()
    request.session["csrf"] = csrf_token
    logger.info(
        "Issued session for user_id={user_id} email={email} client={client} path={path}",
        user_id=principal.id,
        email=principal.email,
        client=request.client.host if request.client else "unknown",
        path=request.url.path,
    )
    return SessionData(user=principal, csrf_token=csrf_token)


def set_csrf_cookie(response: Response, csrf_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        settings.csrf_cookie,
        csrf_token,
        httponly=False,
        samesite="lax",
        secure=settings.env == "production",
        path="/",
    )


def clear_csrf_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(settings.csrf_cookie, path="/")


def clear_session(request: Request) -> None:
    request.session.clear()
    logger.info(
        "Cleared session client={client} path={path}",
        client=request.client.host if request.client else "unknown",
        path=request.url.path,
    )


def read_session(request: Request) -> SessionData | None:
    user_data = request.session.get("user")
    csrf = request.session.get("csrf")
    if not user_data or not csrf:
        return None
    if "role" not in user_data:
        user_data["role"] = Role.employee.value
    principal = UserPrincipal(**user_data)
    return SessionData(user=principal, csrf_token=str(csrf))

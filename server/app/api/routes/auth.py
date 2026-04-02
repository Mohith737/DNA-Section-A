from __future__ import annotations

from typing import cast

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import db_session
from app.auth.deps import optional_user, require_user
from app.auth.google import clear_google_oauth_state, fetch_google_profile, google_client
from app.auth.models import UserPrincipal
from app.auth.session import (
    clear_csrf_cookie,
    clear_session,
    issue_session,
    read_session,
    set_csrf_cookie,
)
from app.core.config import get_settings
from app.core.roles import Role
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/login/google")
async def login_google(request: Request) -> RedirectResponse:
    settings = get_settings()
    redirect_url = (
        settings.google_redirect_url
        or f"{settings.resolved_base_url.rstrip('/')}/auth/oauth/callback"
    )
    if not redirect_url:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth not configured",
        )
    client = google_client().create_client("google")
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth not configured",
        )
    clear_google_oauth_state(request)
    return cast(RedirectResponse, await client.authorize_redirect(request, redirect_url))


@router.get("/oauth/callback")
async def oauth_callback(
    request: Request, session: AsyncSession = Depends(db_session)
) -> RedirectResponse:
    google_user = await fetch_google_profile(request)
    user = await auth_service.get_or_create_oauth_user(
        session=session,
        email=google_user.email,
        full_name=google_user.full_name,
        oauth_sub=google_user.sub,
    )
    role = Role(user.role)
    principal = UserPrincipal(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role,
    )
    session_data = issue_session(request, principal)
    redirect_target = _role_redirect(role.value)
    response = RedirectResponse(url=redirect_target, status_code=307)
    set_csrf_cookie(response, session_data.csrf_token)
    return response


@router.post("/logout")
async def logout(request: Request, response: Response) -> dict[str, str]:
    clear_session(request)
    clear_csrf_cookie(response)
    redirect_target = get_settings().post_logout_redirect or "/"
    return {"redirect": redirect_target}


class PasswordLoginIn(BaseModel):
    email: EmailStr
    password: str


class PasswordLoginOut(BaseModel):
    redirect: str
    csrf: str


@router.post("/login/password", response_model=PasswordLoginOut)
async def login_password(
    payload: PasswordLoginIn,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(db_session),
) -> PasswordLoginOut:
    user = await auth_service.authenticate_admin_password(
        session, str(payload.email), payload.password
    )
    role = Role(user.role)
    principal = UserPrincipal(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=role,
    )
    session_data = issue_session(request, principal)
    set_csrf_cookie(response, session_data.csrf_token)
    redirect_target = _role_redirect(role.value)
    return PasswordLoginOut(redirect=redirect_target, csrf=session_data.csrf_token)


@router.get("/session")
async def session_info(
    request: Request,
    response: Response,
    _: UserPrincipal = Depends(require_user),
) -> dict[str, str]:
    """
    Return CSRF token for the current session.
    """

    session = read_session(request)
    if session:
        set_csrf_cookie(response, session.csrf_token)
    return {"csrf": session.csrf_token if session else ""}


@router.get("/me", response_model=UserPrincipal | None)
async def me(user: UserPrincipal | None = Depends(optional_user)) -> UserPrincipal | None:
    """
    Return the current authenticated user based on the session cookie.
    Returns null when no active session is present.
    """

    return user


def _role_redirect(role: str) -> str:
    settings = get_settings()
    if role == Role.admin.value:
        return "/admin"
    if role == Role.manager.value:
        return "/manager"
    if role == Role.hr.value:
        return "/hr/approvals"
    return settings.post_login_redirect or "/"

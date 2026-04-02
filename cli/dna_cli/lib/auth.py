#!/usr/bin/env python3
"""DNA authentication helpers."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse, urlunparse

from playwright.async_api import async_playwright

from .config import get_active_env, list_envs, validate_env
from .environment import Environment

SESSION_COOKIE_NAME = "ts_session"
CSRF_COOKIE_NAME = "ts_csrf"

_USER_DATA_DIR = Path.home() / ".dna"
_PLAYWRIGHT_PROFILE_DIR = _USER_DATA_DIR / "playwright_profile"


@dataclass(frozen=True)
class Credentials:
    session_cookie: str
    csrf_token: str
    base_url: str
    expires_at: datetime


def _get_credentials_file(env_name: str) -> Path:
    return _USER_DATA_DIR / f"{env_name}.credentials.json"


def _load_credentials(env_name: str) -> Credentials | None:
    creds_file = _get_credentials_file(env_name)
    if not creds_file.exists():
        return None
    try:
        with open(creds_file) as handle:
            data = json.load(handle)
        expires_at = datetime.fromisoformat(data.get("expires_at", ""))
        if datetime.now(UTC) >= expires_at:
            return None
        return Credentials(
            session_cookie=data["session_cookie"],
            csrf_token=data["csrf_token"],
            base_url=data["base_url"],
            expires_at=expires_at,
        )
    except (json.JSONDecodeError, KeyError, ValueError, OSError):
        return None


def _save_credentials(env_name: str, creds: Credentials) -> None:
    _USER_DATA_DIR.mkdir(exist_ok=True)
    data = {
        "base_url": creds.base_url,
        "session_cookie": creds.session_cookie,
        "csrf_token": creds.csrf_token,
        "created_at": datetime.now(UTC).isoformat(),
        "expires_at": creds.expires_at.isoformat(),
    }
    with open(_get_credentials_file(env_name), "w") as handle:
        json.dump(data, handle, indent=2)


def _delete_credentials(env_name: str) -> None:
    creds_file = _get_credentials_file(env_name)
    if creds_file.exists():
        creds_file.unlink()


def _parse_cookie_expires(cookie: dict) -> datetime:
    expires = cookie.get("expires")
    if expires is None or expires == -1:
        return datetime.now(UTC).replace(hour=23, minute=59, second=59)
    return datetime.fromtimestamp(expires, tz=UTC)


async def _authenticate(env: Environment) -> Credentials:
    login_url = f"{env.base_url}/login"

    def candidate_urls() -> list[str]:
        urls = {env.base_url}
        if "localhost" in env.base_url:
            urls.add(env.base_url.replace("localhost", "127.0.0.1"))
        if "127.0.0.1" in env.base_url:
            urls.add(env.base_url.replace("127.0.0.1", "localhost"))
        return list(urls)

    async with async_playwright() as playwright:
        context = await playwright.chromium.launch_persistent_context(
            _PLAYWRIGHT_PROFILE_DIR,
            headless=False,
            channel="chrome",
        )
        page = await context.new_page()
        try:
            await page.goto(login_url)
            await page.wait_for_load_state("networkidle")
        except Exception as exc:
            print(f"Warning: failed to load {login_url}: {exc}")
            print("You can still use the browser window to navigate and log in.")

        async def _cookie_summary(url: str) -> str:
            try:
                cookies = await context.cookies(url)
            except Exception as exc:
                return f"{url}: error reading cookies ({exc})"
            if not cookies:
                return f"{url}: no cookies"
            names = ", ".join(sorted({cookie["name"] for cookie in cookies}))
            return f"{url}: {names}"

        async def _find_cookies() -> tuple[dict | None, dict | None, str | None]:
            session_cookie = None
            csrf_cookie = None
            session_domain: str | None = None
            for url in candidate_urls():
                cookies = await context.cookies(url)
                if session_cookie is None:
                    session_cookie = next(
                        (cookie for cookie in cookies if cookie["name"] == SESSION_COOKIE_NAME),
                        None,
                    )
                    if session_cookie:
                        session_domain = session_cookie.get("domain")
                if csrf_cookie is None:
                    csrf_cookie = next(
                        (cookie for cookie in cookies if cookie["name"] == CSRF_COOKIE_NAME),
                        None,
                    )
                if session_cookie and csrf_cookie:
                    break
            if session_domain:
                session_domain = session_domain.lstrip(".")
            return session_cookie, csrf_cookie, session_domain

        def _auth_base_url(session_domain: str | None) -> str:
            if not session_domain:
                return env.base_url
            parsed = urlparse(env.base_url)
            netloc = session_domain
            if parsed.port:
                netloc = f"{session_domain}:{parsed.port}"
            return urlunparse(parsed._replace(netloc=netloc))

        async def has_session_cookie() -> bool:
            session_cookie, _, _ = await _find_cookies()
            return session_cookie is not None

        async def fetch_csrf_from_session(base_url: str) -> str | None:
            try:
                result = await page.evaluate(
                    """
                    async (url) => {
                      try {
                        const res = await fetch(url, { credentials: "include" });
                        const text = await res.text();
                        if (!res.ok) {
                          return { ok: false, status: res.status, body: text };
                        }
                        try {
                          const data = JSON.parse(text);
                          return { ok: true, data };
                        } catch {
                          return { ok: false, status: res.status, body: text };
                        }
                      } catch (err) {
                        return { ok: false, error: String(err) };
                      }
                    }
                    """,
                    f"{base_url}/auth/session",
                )
                if not isinstance(result, dict):
                    return None
                if not result.get("ok"):
                    print(
                        "CSRF fetch failed:",
                        result.get("status"),
                        result.get("error") or result.get("body"),
                    )
                    return None
                data = result.get("data")
                token = data.get("csrf") if isinstance(data, dict) else None
                return token or None
            except Exception as exc:
                print(f"CSRF fetch failed with exception: {exc}")
                return None

        async def _auth_status(url: str) -> int | None:
            try:
                result = await page.evaluate(
                    """
                    async (url) => {
                      try {
                        const res = await fetch(url, { credentials: "include" });
                        return { status: res.status };
                      } catch (err) {
                        return { error: String(err) };
                      }
                    }
                    """,
                    url,
                )
                if isinstance(result, dict) and "status" in result:
                    return int(result["status"])
            except Exception:
                return None
            return None

        async def is_authenticated() -> bool:
            if not await has_session_cookie():
                return False
            status = await _auth_status(f"{env.base_url}/auth/me")
            return status == 200

        if await is_authenticated():
            print("Already authenticated (verified /auth/me)")
        else:
            print("Waiting for authentication... (complete login in browser)")
            print("The browser will close automatically once you're logged in.")
            attempts = 0
            while True:
                await page.wait_for_timeout(1500)
                attempts += 1
                authed = await is_authenticated()
                if authed:
                    print("Authentication detected!")
                    break
                if attempts % 10 == 0:
                    for url in candidate_urls():
                        summary = await _cookie_summary(url)
                        print(f"Cookie check: {summary}")
                    try:
                        result = await page.evaluate(
                            """
                            async (url) => {
                              try {
                                const res = await fetch(url, { credentials: "include" });
                                return { status: res.status };
                              } catch (err) {
                                return { error: String(err) };
                              }
                            }
                            """,
                            f"{env.base_url}/auth/me",
                        )
                        if isinstance(result, dict) and "status" in result:
                            print(
                                f"Still waiting... /auth/me status={result['status']} "
                                f"url={env.base_url}"
                            )
                        elif isinstance(result, dict) and "error" in result:
                            print(f"Still waiting... /auth/me error: {result['error']}")
                    except Exception as exc:
                        print(f"Still waiting... /auth/me error: {exc}")

        session_cookie, csrf_cookie, session_domain = await _find_cookies()
        auth_base_url = _auth_base_url(session_domain)
        if not csrf_cookie:
            csrf_token = await fetch_csrf_from_session(auth_base_url)
            if csrf_token:
                csrf_cookie = {"value": csrf_token}

        if not session_cookie:
            raise RuntimeError("Authentication failed - missing session cookie")
        if not csrf_cookie:
            raise RuntimeError("Authentication failed - missing CSRF token")

        expires_at = _parse_cookie_expires(session_cookie)
        await context.close()

        return Credentials(
            session_cookie=session_cookie["value"],
            csrf_token=csrf_cookie["value"],
            base_url=env.base_url,
            expires_at=expires_at,
        )


async def get_credentials(env: Environment | None = None) -> Credentials:
    if env is None:
        env = Environment.from_active()
    creds = _load_credentials(env.name)
    if creds:
        return creds
    creds = await _authenticate(env)
    _save_credentials(env.name, creds)
    return creds


async def get_credentials_for_env(env_name: str) -> Credentials:
    if not validate_env(env_name):
        raise ValueError(f"Invalid environment: {env_name}. Valid: {', '.join(list_envs())}")
    env = Environment.from_name(env_name)
    return await get_credentials(env)


def clear_credentials(env_name: str | None = None) -> None:
    if env_name is None:
        env_name = get_active_env()
    if not env_name:
        raise RuntimeError("No active environment set")
    if not validate_env(env_name):
        raise ValueError(f"Invalid environment: {env_name}. Valid: {', '.join(list_envs())}")
    _delete_credentials(env_name)


def store_credentials(env_name: str, creds: Credentials) -> None:
    _save_credentials(env_name, creds)


def get_auth_status(env_name: str | None = None) -> dict:
    if env_name is None:
        env_name = get_active_env()
        if not env_name:
            return {"status": "no_active_environment", "environment": None}
    if not validate_env(env_name):
        raise ValueError(f"Invalid environment: {env_name}. Valid: {', '.join(list_envs())}")

    creds = _load_credentials(env_name)
    if creds:
        now = datetime.now(UTC)
        is_expired = now >= creds.expires_at
        return {
            "status": "expired" if is_expired else "authenticated",
            "environment": env_name,
            "expires_at": creds.expires_at.isoformat(),
            "expired": is_expired,
        }
    return {"status": "not_authenticated", "environment": env_name}

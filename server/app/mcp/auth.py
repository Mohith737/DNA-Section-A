from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

_DEFAULT_BASE_URL = "http://localhost:5173"


class McpAuthError(RuntimeError):
    pass


@dataclass(frozen=True)
class McpAuth:
    base_url: str
    session_cookie: str
    csrf_token: str


def load_mcp_auth() -> McpAuth:
    base_url_override = os.getenv("DNA_MCP_BASE_URL")
    session_cookie = os.getenv("DNA_MCP_SESSION_COOKIE")
    csrf_token = os.getenv("DNA_MCP_CSRF_TOKEN")

    if bool(session_cookie) != bool(csrf_token):
        raise McpAuthError("Set both DNA_MCP_SESSION_COOKIE and DNA_MCP_CSRF_TOKEN, or neither.")

    if session_cookie and csrf_token:
        return McpAuth(
            base_url=_normalize_base_url(base_url_override or _DEFAULT_BASE_URL),
            session_cookie=session_cookie,
            csrf_token=csrf_token,
        )

    explicit_path = _credentials_path_from_env()
    if explicit_path is not None:
        return _load_auth_from_file(explicit_path, base_url_override)

    default_path = _credentials_dir() / "local.credentials.json"
    if default_path.exists():
        return _load_auth_from_file(default_path, base_url_override)

    raise McpAuthError(
        "No MCP auth found.\n"
        "Option 1 (recommended): run `./cli/dna env activate local` and `./cli/dna auth login`, "
        "then retry.\n"
        "Option 2: set DNA_MCP_SESSION_COOKIE and DNA_MCP_CSRF_TOKEN.\n"
        "Option 3: provide CLI credentials at ~/.dna/local.credentials.json."
    )


def _credentials_path_from_env() -> Path | None:
    credentials_file = os.getenv("DNA_MCP_CREDENTIALS_FILE")
    if credentials_file:
        return Path(credentials_file).expanduser()

    credentials_env = os.getenv("DNA_MCP_CREDENTIALS_ENV")
    if credentials_env:
        return _credentials_dir() / f"{credentials_env}.credentials.json"

    return None


def _credentials_dir() -> Path:
    return Path.home() / ".dna"


def _load_auth_from_file(path: Path, base_url_override: str | None) -> McpAuth:
    if not path.exists():
        raise McpAuthError(f"Credentials file not found: {path}")

    try:
        with path.open(encoding="utf-8") as handle:
            payload = cast(dict[str, object], json.load(handle))
    except (OSError, json.JSONDecodeError) as exc:
        raise McpAuthError(f"Unable to read credentials file: {path}") from exc

    session_cookie = payload.get("session_cookie")
    csrf_token = payload.get("csrf_token")
    file_base_url = payload.get("base_url")
    expires_at = payload.get("expires_at")

    if not isinstance(session_cookie, str) or not session_cookie:
        raise McpAuthError(f"Credentials file missing session_cookie: {path}")
    if not isinstance(csrf_token, str) or not csrf_token:
        raise McpAuthError(f"Credentials file missing csrf_token: {path}")

    if isinstance(expires_at, str) and _is_expired(expires_at):
        raise McpAuthError(f"Credentials have expired: {path}")

    base_url = (
        _normalize_base_url(base_url_override)
        if base_url_override
        else _normalize_base_url(
            file_base_url if isinstance(file_base_url, str) else _DEFAULT_BASE_URL
        )
    )

    return McpAuth(
        base_url=base_url,
        session_cookie=session_cookie,
        csrf_token=csrf_token,
    )


def _is_expired(expires_at: str) -> bool:
    parsed_value = expires_at.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(parsed_value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return datetime.now(UTC) >= parsed


def _normalize_base_url(base_url: str) -> str:
    normalized = base_url.strip().rstrip("/")
    if not normalized:
        raise McpAuthError("Base URL cannot be empty")
    if not normalized.startswith(("http://", "https://")):
        raise McpAuthError("Base URL must start with http:// or https://")
    return normalized

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.mcp.auth import McpAuthError, load_mcp_auth


def _write_credentials(path: Path, payload: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _clear_mcp_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in [
        "DNA_MCP_BASE_URL",
        "DNA_MCP_SESSION_COOKIE",
        "DNA_MCP_CSRF_TOKEN",
        "DNA_MCP_CREDENTIALS_FILE",
        "DNA_MCP_CREDENTIALS_ENV",
    ]:
        monkeypatch.delenv(key, raising=False)


def test_env_credentials_take_precedence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_mcp_env(monkeypatch)
    monkeypatch.setenv("HOME", str(tmp_path))
    _write_credentials(
        tmp_path / ".dna" / "local.credentials.json",
        {
            "base_url": "http://file.example",
            "session_cookie": "file-session",
            "csrf_token": "file-csrf",
            "expires_at": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
        },
    )
    monkeypatch.setenv("DNA_MCP_BASE_URL", "http://override.example/")
    monkeypatch.setenv("DNA_MCP_SESSION_COOKIE", "env-session")
    monkeypatch.setenv("DNA_MCP_CSRF_TOKEN", "env-csrf")

    auth = load_mcp_auth()

    assert auth.base_url == "http://override.example"
    assert auth.session_cookie == "env-session"
    assert auth.csrf_token == "env-csrf"


def test_loads_from_credentials_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_mcp_env(monkeypatch)
    monkeypatch.setenv("HOME", str(tmp_path))
    target = tmp_path / ".dna" / "dev.credentials.json"
    _write_credentials(
        target,
        {
            "base_url": "http://localhost:5173",
            "session_cookie": "file-session",
            "csrf_token": "file-csrf",
            "expires_at": (datetime.now(UTC) + timedelta(minutes=30)).isoformat(),
        },
    )
    monkeypatch.setenv("DNA_MCP_CREDENTIALS_ENV", "dev")

    auth = load_mcp_auth()

    assert auth.base_url == "http://localhost:5173"
    assert auth.session_cookie == "file-session"
    assert auth.csrf_token == "file-csrf"


def test_rejects_partial_env_auth(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_mcp_env(monkeypatch)
    monkeypatch.setenv("DNA_MCP_SESSION_COOKIE", "only-session")

    with pytest.raises(McpAuthError):
        load_mcp_auth()


def test_rejects_expired_credentials_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_mcp_env(monkeypatch)
    monkeypatch.setenv("HOME", str(tmp_path))
    target = tmp_path / ".dna" / "expired.credentials.json"
    _write_credentials(
        target,
        {
            "base_url": "http://localhost:5173",
            "session_cookie": "file-session",
            "csrf_token": "file-csrf",
            "expires_at": (datetime.now(UTC) - timedelta(minutes=1)).isoformat(),
        },
    )
    monkeypatch.setenv("DNA_MCP_CREDENTIALS_FILE", str(target))

    with pytest.raises(McpAuthError):
        load_mcp_auth()

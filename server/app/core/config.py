from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

SERVER_DIR = Path(__file__).resolve().parents[2]


class AdminJwtKey(BaseModel):
    kid: str
    key: str


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=SERVER_DIR / ".env", extra="ignore")

    env: Literal["development", "test", "production"] = "development"
    database_url: str | None = None
    session_secret: str = "dev-session-secret"
    session_cookie: str = "ts_session"
    csrf_cookie: str = "ts_csrf"
    csrf_header: str = "X-CSRF-Token"

    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_url: str | None = None
    base_url: str | None = None

    @property
    def resolved_base_url(self) -> str:
        if self.base_url:
            return self.base_url
        import logging

        logging.getLogger(__name__).warning(
            "BASE_URL not set; defaulting to http://localhost:5173. "
            "Set BASE_URL to your public domain in production."
        )
        return "http://localhost:5173"

    post_login_redirect: str | None = None
    post_logout_redirect: str | None = None
    allow_impersonate: bool = False
    admin_jwt_public_keys: Annotated[list[AdminJwtKey], NoDecode] = []
    test_user_domain: str = "dna.example.com"

    @field_validator("admin_jwt_public_keys", mode="before")
    @classmethod
    def parse_admin_jwt_public_keys(cls, value: object) -> object:
        if value is None or value == "":
            return []
        if isinstance(value, list):
            return value
        if not isinstance(value, str):
            return value

        raw = value.strip()
        if not raw:
            return []

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            # Backward-compatibility for malformed values like:
            # [{kid:abc,key:base64...},{kid:def,key:base64...}]
            items: list[dict[str, str]] = []
            for body in re.findall(r"\{([^{}]+)\}", raw):
                entry: dict[str, str] = {}
                for pair in body.split(","):
                    if ":" not in pair:
                        continue
                    key, val = pair.split(":", 1)
                    entry[key.strip()] = val.strip()
                if "kid" in entry and "key" in entry:
                    items.append({"kid": entry["kid"], "key": entry["key"]})
            if items:
                return items
            raise

    # Frontend SPA distribution (when bundled with the API)
    # If unset, defaults to "app/frontend-dist" next to this file
    frontend_dist_path: str | None = None

    # Security Headers
    enable_security_headers: bool = True
    allowed_hosts: list[str] = ["*"]

    # MCP server
    mcp_transport: Literal["stdio"] = "stdio"
    mcp_server_name: str = "dna"
    mcp_allow_in_production: bool = False

    # Database Connection Pool Settings
    # Recommended values vary by database and deployment:
    # - SQLite: No pool (uses NullPool automatically)
    # - PostgreSQL Dev: pool_size=5, max_overflow=10
    # - PostgreSQL Prod: pool_size=20, max_overflow=40
    # - MySQL: Same as PostgreSQL, but consider pool_recycle=3600
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_pre_ping: bool = True
    db_pool_recycle: int = 3600  # 1 hour in seconds
    db_echo: bool = False

    @property
    def effective_db_url(self) -> str:
        if self.database_url:
            return self.database_url
        if self.env == "test":
            return f"sqlite+aiosqlite:///{SERVER_DIR / 'test.db'}"
        return f"sqlite+aiosqlite:///{SERVER_DIR / 'local.db'}"

    @property
    def resolved_frontend_dist(self) -> Path | None:
        """
        Returns the SPA dist directory if present.

        In production Docker builds, we set FRONTEND_DIST_PATH to the copied
        Vite build output. Locally, developers can point this to their
        `client/dist` if they run `npm run build`.
        """

        if self.frontend_dist_path:
            candidate = Path(self.frontend_dist_path).expanduser().resolve()
            if candidate.exists():
                return candidate
        default = Path(__file__).resolve().parent.parent / "frontend-dist"
        return default if default.exists() else None

    @model_validator(mode="after")
    def validate_production_security(self) -> Settings:
        if self.env == "production":
            if self.session_secret == "dev-session-secret":
                raise ValueError("SESSION_SECRET must be set in production")
            if self.allow_impersonate:
                raise ValueError("ALLOW_IMPERSONATE must be false in production")
            if not self.enable_security_headers:
                raise ValueError("ENABLE_SECURITY_HEADERS must be true in production")
            if not self.allowed_hosts or "*" in self.allowed_hosts:
                if not self.base_url:
                    raise ValueError(
                        "ALLOWED_HOSTS must be set to explicit hostnames in production"
                    )
                host = urlparse(self.base_url).hostname
                if not host:
                    raise ValueError("BASE_URL must be a valid URL with hostname in production")
                self.allowed_hosts = [host]
            if self.google_redirect_url and not self.google_redirect_url.startswith("https://"):
                raise ValueError("GOOGLE_REDIRECT_URL must use https:// in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

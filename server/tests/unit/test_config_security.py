from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_rejects_dev_session_secret_in_production() -> None:
    with pytest.raises(ValidationError):
        Settings(
            env="production",
            session_secret="dev-session-secret",
            allow_impersonate=False,
        )


def test_rejects_impersonation_in_production() -> None:
    with pytest.raises(ValidationError):
        Settings(
            env="production",
            session_secret="super-secret-for-production",
            allow_impersonate=True,
        )


def test_allows_safe_production_config() -> None:
    settings = Settings(
        env="production",
        session_secret="super-secret-for-production",
        allow_impersonate=False,
        allowed_hosts=["dna.example.com"],
        google_redirect_url="https://dna.example.com/auth/oauth/callback",
    )
    assert settings.env == "production"
    assert settings.allow_impersonate is False


def test_derives_allowed_hosts_from_base_url_in_production() -> None:
    settings = Settings(
        env="production",
        session_secret="super-secret-for-production",
        allow_impersonate=False,
        base_url="https://dna.example.com",
        google_redirect_url="https://dna.example.com/auth/oauth/callback",
    )
    assert settings.allowed_hosts == ["dna.example.com"]

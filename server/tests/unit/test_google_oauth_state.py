from __future__ import annotations

from types import SimpleNamespace
from typing import cast

from fastapi import Request

from app.auth.google import clear_google_oauth_state


def _request_with_session(session_data: dict[str, object]) -> Request:
    return cast(Request, SimpleNamespace(session=session_data))


def test_clear_google_oauth_state_removes_only_google_state_keys() -> None:
    request = _request_with_session(
        {
            "_state_google_first": {"nonce": "a"},
            "_state_google_second": {"nonce": "b"},
            "user": {"email": "user@dna.example.com"},
            "csrf": "token",
        }
    )

    clear_google_oauth_state(request)

    assert "_state_google_first" not in request.session
    assert "_state_google_second" not in request.session
    assert request.session["user"] == {"email": "user@dna.example.com"}
    assert request.session["csrf"] == "token"


def test_clear_google_oauth_state_noop_when_no_google_state_keys_present() -> None:
    request = _request_with_session({"user": {"email": "user@dna.example.com"}})

    clear_google_oauth_state(request)

    assert request.session == {"user": {"email": "user@dna.example.com"}}

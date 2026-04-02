from __future__ import annotations

from datetime import date

import httpx
import pytest

from app.mcp.client import DnaApiClient, DnaApiError


async def test_client_sends_session_and_csrf_headers() -> None:
    seen_headers: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        cookie = request.headers.get("cookie")
        csrf = request.headers.get("x-csrf-token")
        referer = request.headers.get("referer")
        seen_headers["cookie"] = cookie or ""
        seen_headers["csrf"] = csrf or ""
        seen_headers["referer"] = referer or ""
        return httpx.Response(200, json=[])

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler), base_url="http://test"
    ) as raw_client:
        api = DnaApiClient(
            base_url="http://test",
            session_cookie="test-session",
            csrf_token="test-csrf",
            http_client=raw_client,
        )
        await api.list_timesheet_entries(date(2026, 1, 1), date(2026, 1, 7))

    assert seen_headers["cookie"] == "ts_csrf=test-csrf; ts_session=test-session"
    assert seen_headers["csrf"] == "test-csrf"
    assert seen_headers["referer"] == "http://test/api/v1/timesheets/entries"


async def test_client_maps_api_error_payload() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={"error": {"code": "week_submitted", "message": "Week is submitted"}},
        )

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler), base_url="http://test"
    ) as raw_client:
        api = DnaApiClient(
            base_url="http://test",
            session_cookie="test-session",
            csrf_token="test-csrf",
            http_client=raw_client,
        )
        with pytest.raises(DnaApiError) as exc_info:
            await api.delete_timesheet_entry(1)

    err = exc_info.value
    assert err.code == "week_submitted"
    assert err.message == "Week is submitted"
    assert err.http_status == 400


async def test_client_maps_validation_error_detail() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            422,
            json={
                "detail": [
                    {
                        "loc": ["body", "minutes"],
                        "msg": "Input should be greater than or equal to 1",
                    }
                ]
            },
        )

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler), base_url="http://test"
    ) as raw_client:
        api = DnaApiClient(
            base_url="http://test",
            session_cookie="test-session",
            csrf_token="test-csrf",
            http_client=raw_client,
        )
        with pytest.raises(DnaApiError) as exc_info:
            await api.create_timesheet_entry(
                project_id=1,
                activity_id=None,
                work_date=date(2026, 1, 1),
                minutes=0,
                description="bad",
            )

    err = exc_info.value
    assert err.code == "http_422"
    assert err.http_status == 422
    assert isinstance(err.details, list)

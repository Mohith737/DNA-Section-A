from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import cast

import httpx

from app.mcp.auth import McpAuth

QueryParams = dict[str, str | int | float | bool | None]


@dataclass(frozen=True)
class DnaApiError(Exception):
    code: str
    message: str
    http_status: int
    details: dict[str, object] | list[object] | str | None = None

    def __str__(self) -> str:
        return f"{self.code}: {self.message} ({self.http_status})"


class DnaApiClient:
    def __init__(
        self,
        base_url: str,
        session_cookie: str,
        csrf_token: str,
        http_client: httpx.AsyncClient | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.session_cookie = session_cookie
        self.csrf_token = csrf_token
        self._owns_client = http_client is None
        self._client = http_client or httpx.AsyncClient(base_url=self.base_url, timeout=30.0)

    @classmethod
    def from_auth(cls, auth: McpAuth, http_client: httpx.AsyncClient | None = None) -> DnaApiClient:
        return cls(
            base_url=auth.base_url,
            session_cookie=auth.session_cookie,
            csrf_token=auth.csrf_token,
            http_client=http_client,
        )

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def list_timesheet_entries(self, from_date: date, to_date: date) -> object:
        return await self._request(
            "GET",
            "/api/v1/timesheets/entries",
            params={"from": from_date.isoformat(), "to": to_date.isoformat()},
        )

    async def create_timesheet_entry(
        self,
        project_id: int | None,
        activity_id: int | None,
        work_date: date,
        minutes: int,
        description: str | None,
    ) -> object:
        payload: dict[str, object] = {
            "work_date": work_date.isoformat(),
            "minutes": minutes,
        }
        if project_id is not None:
            payload["project_id"] = project_id
        if activity_id is not None:
            payload["activity_id"] = activity_id
        if description is not None:
            payload["description"] = description
        return await self._request("POST", "/api/v1/timesheets/entries", json_body=payload)

    async def update_timesheet_entry(
        self,
        entry_id: int,
        minutes: int | None,
        description: str | None,
    ) -> object:
        payload: dict[str, object] = {}
        if minutes is not None:
            payload["minutes"] = minutes
        if description is not None:
            payload["description"] = description
        return await self._request(
            "PATCH",
            f"/api/v1/timesheets/entries/{entry_id}",
            json_body=payload,
        )

    async def delete_timesheet_entry(self, entry_id: int) -> object:
        return await self._request("DELETE", f"/api/v1/timesheets/entries/{entry_id}")

    async def submit_week(self, week_start: date) -> object:
        return await self._request(
            "POST",
            f"/api/v1/timesheets/weeks/{week_start.isoformat()}/submit",
        )

    async def list_projects(self, client_id: int | None) -> object:
        params: QueryParams | None = None
        if client_id is not None:
            params = {"client_id": client_id}
        return await self._request("GET", "/api/v1/projects", params=params)

    async def list_clients(self) -> object:
        return await self._request("GET", "/api/v1/clients")

    async def _request(
        self,
        method: str,
        path: str,
        params: QueryParams | None = None,
        json_body: dict[str, object] | None = None,
    ) -> object:
        normalized_path = path if path.startswith("/") else f"/{path}"
        headers = {
            "X-CSRF-Token": self.csrf_token,
            "Referer": f"{self.base_url}{normalized_path}",
            "Cookie": f"ts_csrf={self.csrf_token}; ts_session={self.session_cookie}",
        }
        response = await self._client.request(
            method,
            normalized_path,
            params=params,
            json=json_body,
            headers=headers,
        )
        payload = _response_payload(response)
        if response.status_code >= 400:
            raise _as_api_error(response, payload)
        return payload


def _response_payload(response: httpx.Response) -> object:
    if not response.content:
        return {}
    try:
        return cast(object, response.json())
    except ValueError:
        text = response.text.strip()
        return text if text else {}


def _as_api_error(response: httpx.Response, payload: object) -> DnaApiError:
    status = response.status_code
    default_code = f"http_{status}"
    default_message = response.reason_phrase or "Request failed"

    if isinstance(payload, dict):
        error_obj = payload.get("error")
        if isinstance(error_obj, dict):
            code = error_obj.get("code")
            message = error_obj.get("message")
            return DnaApiError(
                code=code if isinstance(code, str) and code else default_code,
                message=message if isinstance(message, str) and message else default_message,
                http_status=status,
                details=_coerce_details(payload),
            )
        detail_obj = payload.get("detail")
        if detail_obj is not None:
            return DnaApiError(
                code=default_code,
                message=_detail_message(detail_obj, default_message),
                http_status=status,
                details=_coerce_details(detail_obj),
            )

    if isinstance(payload, str):
        return DnaApiError(
            code=default_code,
            message=payload or default_message,
            http_status=status,
            details=payload or None,
        )

    return DnaApiError(
        code=default_code,
        message=default_message,
        http_status=status,
        details=_coerce_details(payload),
    )


def _detail_message(detail_obj: object, default_message: str) -> str:
    if isinstance(detail_obj, str):
        return detail_obj
    if isinstance(detail_obj, list) and detail_obj:
        first = detail_obj[0]
        if isinstance(first, dict):
            msg = first.get("msg")
            if isinstance(msg, str) and msg:
                return msg
    return default_message


def _coerce_details(details: object) -> dict[str, object] | list[object] | str | None:
    if isinstance(details, dict):
        return cast(dict[str, object], details)
    if isinstance(details, list):
        return cast(list[object], details)
    if isinstance(details, str):
        return details
    return None

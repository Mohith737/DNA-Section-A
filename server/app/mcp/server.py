from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Protocol, cast

from pydantic import ValidationError

from app.mcp.auth import McpAuthError, load_mcp_auth
from app.mcp.client import DnaApiClient
from app.mcp.schemas import (
    ClientsListResult,
    ProjectsListIn,
    ProjectsListResult,
    TimesheetEntriesListIn,
    TimesheetEntriesListResult,
    TimesheetEntryCreateIn,
    TimesheetEntryDeleteIn,
    TimesheetEntryDeleteResult,
    TimesheetEntryResult,
    TimesheetEntryUpdateIn,
    TimesheetWeekResult,
    TimesheetWeekSubmitIn,
    ToolErrorOut,
)
from app.mcp.tools import (
    clients_list,
    projects_list,
    timesheet_entries_list,
    timesheet_entry_create,
    timesheet_entry_delete,
    timesheet_entry_update,
    timesheet_week_submit,
)

if TYPE_CHECKING:
    from mcp.server.fastmcp import FastMCP


class _SchemaModel(Protocol):
    @classmethod
    def model_validate(cls, obj: object) -> object: ...


type _ResultModel = (
    type[TimesheetEntriesListResult]
    | type[TimesheetEntryResult]
    | type[TimesheetEntryDeleteResult]
    | type[TimesheetWeekResult]
    | type[ProjectsListResult]
    | type[ClientsListResult]
)


def create_mcp_server(
    api_client: DnaApiClient | None = None,
    *,
    server_name: str = "dna",
) -> FastMCP:
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise RuntimeError(
            "MCP server dependency is missing. Install server dependencies with "
            "`cd server && uv sync --extra dev`."
        ) from exc

    client = api_client
    mcp = FastMCP(server_name)

    def _get_client() -> DnaApiClient:
        nonlocal client
        if client is None:
            client = DnaApiClient.from_auth(load_mcp_auth())
        return client

    @mcp.tool(
        name="timesheet_entries_list",
        description="List timesheet entries for the authenticated user in an inclusive date range.",
    )
    async def _timesheet_entries_list(from_date: str, to_date: str) -> dict[str, object]:
        validation = _validate(
            TimesheetEntriesListIn,
            {"from_date": from_date, "to_date": to_date},
            TimesheetEntriesListResult,
        )
        if validation is not None:
            return validation
        payload = TimesheetEntriesListIn.model_validate(
            {"from_date": from_date, "to_date": to_date}
        )
        try:
            result = await timesheet_entries_list(_get_client(), payload)
        except McpAuthError as exc:
            return _auth_error(TimesheetEntriesListResult, exc)
        return cast(dict[str, object], result.model_dump(mode="json"))

    @mcp.tool(
        name="timesheet_entry_create",
        description="Create a timesheet entry for the authenticated user.",
    )
    async def _timesheet_entry_create(
        work_date: str,
        minutes: int,
        project_id: int | None = None,
        activity_id: int | None = None,
        description: str | None = None,
    ) -> dict[str, object]:
        raw_payload: dict[str, object] = {
            "project_id": project_id,
            "activity_id": activity_id,
            "work_date": work_date,
            "minutes": minutes,
            "description": description,
        }
        validation = _validate(TimesheetEntryCreateIn, raw_payload, TimesheetEntryResult)
        if validation is not None:
            return validation
        payload = TimesheetEntryCreateIn.model_validate(raw_payload)
        try:
            result = await timesheet_entry_create(_get_client(), payload)
        except McpAuthError as exc:
            return _auth_error(TimesheetEntryResult, exc)
        return cast(dict[str, object], result.model_dump(mode="json"))

    @mcp.tool(
        name="timesheet_entry_update",
        description="Update minutes and/or description for a timesheet entry.",
    )
    async def _timesheet_entry_update(
        entry_id: int,
        minutes: int | None = None,
        description: str | None = None,
    ) -> dict[str, object]:
        raw_payload: dict[str, object] = {
            "entry_id": entry_id,
            "minutes": minutes,
            "description": description,
        }
        validation = _validate(TimesheetEntryUpdateIn, raw_payload, TimesheetEntryResult)
        if validation is not None:
            return validation
        payload = TimesheetEntryUpdateIn.model_validate(raw_payload)
        try:
            result = await timesheet_entry_update(_get_client(), payload)
        except McpAuthError as exc:
            return _auth_error(TimesheetEntryResult, exc)
        return cast(dict[str, object], result.model_dump(mode="json"))

    @mcp.tool(
        name="timesheet_entry_delete",
        description="Delete a timesheet entry.",
    )
    async def _timesheet_entry_delete(entry_id: int) -> dict[str, object]:
        raw_payload: dict[str, object] = {"entry_id": entry_id}
        validation = _validate(TimesheetEntryDeleteIn, raw_payload, TimesheetEntryDeleteResult)
        if validation is not None:
            return validation
        payload = TimesheetEntryDeleteIn.model_validate(raw_payload)
        try:
            result = await timesheet_entry_delete(_get_client(), payload)
        except McpAuthError as exc:
            return _auth_error(TimesheetEntryDeleteResult, exc)
        return cast(dict[str, object], result.model_dump(mode="json"))

    @mcp.tool(
        name="timesheet_week_submit",
        description="Submit a timesheet week for approval.",
    )
    async def _timesheet_week_submit(week_start: str) -> dict[str, object]:
        raw_payload: dict[str, object] = {"week_start": week_start}
        validation = _validate(TimesheetWeekSubmitIn, raw_payload, TimesheetWeekResult)
        if validation is not None:
            return validation
        payload = TimesheetWeekSubmitIn.model_validate(raw_payload)
        try:
            result = await timesheet_week_submit(_get_client(), payload)
        except McpAuthError as exc:
            return _auth_error(TimesheetWeekResult, exc)
        return cast(dict[str, object], result.model_dump(mode="json"))

    @mcp.tool(
        name="projects_list",
        description="List projects, optionally filtered by client_id.",
    )
    async def _projects_list(client_id: int | None = None) -> dict[str, object]:
        raw_payload: dict[str, object] = {"client_id": client_id}
        validation = _validate(ProjectsListIn, raw_payload, ProjectsListResult)
        if validation is not None:
            return validation
        payload = ProjectsListIn.model_validate(raw_payload)
        try:
            result = await projects_list(_get_client(), payload)
        except McpAuthError as exc:
            return _auth_error(ProjectsListResult, exc)
        return cast(dict[str, object], result.model_dump(mode="json"))

    @mcp.tool(
        name="clients_list",
        description="List clients visible to the authenticated user.",
    )
    async def _clients_list() -> dict[str, object]:
        try:
            result = await clients_list(_get_client())
        except McpAuthError as exc:
            return _auth_error(ClientsListResult, exc)
        return cast(dict[str, object], result.model_dump(mode="json"))

    return mcp


def _validate(
    schema: type[_SchemaModel],
    payload: Mapping[str, object],
    result_model: _ResultModel,
) -> dict[str, object] | None:
    try:
        schema.model_validate(payload)
    except ValidationError as exc:
        error = ToolErrorOut(
            code="validation_error",
            message="Invalid tool arguments.",
            http_status=422,
            details=cast(list[object], exc.errors()),
        )
        result = result_model(ok=False, error=error)
        return cast(dict[str, object], result.model_dump(mode="json"))
    return None


def _auth_error(result_model: _ResultModel, exc: McpAuthError) -> dict[str, object]:
    error = ToolErrorOut(
        code="auth_error",
        message="MCP authentication is not available.",
        http_status=401,
        details=str(exc),
    )
    result = result_model(ok=False, error=error)
    return cast(dict[str, object], result.model_dump(mode="json"))

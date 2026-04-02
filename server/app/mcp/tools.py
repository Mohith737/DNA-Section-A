from __future__ import annotations

from typing import cast

from pydantic import TypeAdapter, ValidationError

from app.mcp.client import DnaApiClient, DnaApiError
from app.mcp.schemas import (
    ClientOut,
    ClientsListResult,
    ProjectOut,
    ProjectsListIn,
    ProjectsListResult,
    TimesheetEntriesListIn,
    TimesheetEntriesListResult,
    TimesheetEntryCreateIn,
    TimesheetEntryDeleteIn,
    TimesheetEntryDeleteOut,
    TimesheetEntryDeleteResult,
    TimesheetEntryOut,
    TimesheetEntryResult,
    TimesheetEntryUpdateIn,
    TimesheetWeekOut,
    TimesheetWeekResult,
    TimesheetWeekSubmitIn,
    ToolErrorOut,
)

_entries_adapter = TypeAdapter(list[TimesheetEntryOut])
_projects_adapter = TypeAdapter(list[ProjectOut])
_clients_adapter = TypeAdapter(list[ClientOut])


async def timesheet_entries_list(
    api_client: DnaApiClient, payload: TimesheetEntriesListIn
) -> TimesheetEntriesListResult:
    try:
        raw = await api_client.list_timesheet_entries(payload.from_date, payload.to_date)
        entries = _entries_adapter.validate_python(raw)
        return TimesheetEntriesListResult(ok=True, entries=entries)
    except DnaApiError as exc:
        return TimesheetEntriesListResult(ok=False, error=_tool_error_from_api(exc))
    except ValidationError:
        return TimesheetEntriesListResult(ok=False, error=_internal_schema_error())


async def timesheet_entry_create(
    api_client: DnaApiClient, payload: TimesheetEntryCreateIn
) -> TimesheetEntryResult:
    try:
        raw = await api_client.create_timesheet_entry(
            project_id=payload.project_id,
            activity_id=payload.activity_id,
            work_date=payload.work_date,
            minutes=payload.minutes,
            description=payload.description,
        )
        entry = TimesheetEntryOut.model_validate(raw)
        return TimesheetEntryResult(ok=True, entry=entry)
    except DnaApiError as exc:
        return TimesheetEntryResult(ok=False, error=_tool_error_from_api(exc))
    except ValidationError:
        return TimesheetEntryResult(ok=False, error=_internal_schema_error())


async def timesheet_entry_update(
    api_client: DnaApiClient, payload: TimesheetEntryUpdateIn
) -> TimesheetEntryResult:
    try:
        raw = await api_client.update_timesheet_entry(
            entry_id=payload.entry_id,
            minutes=payload.minutes,
            description=payload.description,
        )
        entry = TimesheetEntryOut.model_validate(raw)
        return TimesheetEntryResult(ok=True, entry=entry)
    except DnaApiError as exc:
        return TimesheetEntryResult(ok=False, error=_tool_error_from_api(exc))
    except ValidationError:
        return TimesheetEntryResult(ok=False, error=_internal_schema_error())


async def timesheet_entry_delete(
    api_client: DnaApiClient, payload: TimesheetEntryDeleteIn
) -> TimesheetEntryDeleteResult:
    try:
        raw = await api_client.delete_timesheet_entry(entry_id=payload.entry_id)
        result = TimesheetEntryDeleteOut.model_validate(raw)
        return TimesheetEntryDeleteResult(ok=True, result=result)
    except DnaApiError as exc:
        return TimesheetEntryDeleteResult(ok=False, error=_tool_error_from_api(exc))
    except ValidationError:
        return TimesheetEntryDeleteResult(ok=False, error=_internal_schema_error())


async def timesheet_week_submit(
    api_client: DnaApiClient, payload: TimesheetWeekSubmitIn
) -> TimesheetWeekResult:
    try:
        raw = await api_client.submit_week(week_start=payload.week_start)
        week = TimesheetWeekOut.model_validate(raw)
        return TimesheetWeekResult(ok=True, week=week)
    except DnaApiError as exc:
        return TimesheetWeekResult(ok=False, error=_tool_error_from_api(exc))
    except ValidationError:
        return TimesheetWeekResult(ok=False, error=_internal_schema_error())


async def projects_list(api_client: DnaApiClient, payload: ProjectsListIn) -> ProjectsListResult:
    try:
        raw = await api_client.list_projects(client_id=payload.client_id)
        projects = _projects_adapter.validate_python(raw)
        return ProjectsListResult(ok=True, projects=projects)
    except DnaApiError as exc:
        return ProjectsListResult(ok=False, error=_tool_error_from_api(exc))
    except ValidationError:
        return ProjectsListResult(ok=False, error=_internal_schema_error())


async def clients_list(api_client: DnaApiClient) -> ClientsListResult:
    try:
        raw = await api_client.list_clients()
        clients = _clients_adapter.validate_python(raw)
        return ClientsListResult(ok=True, clients=clients)
    except DnaApiError as exc:
        return ClientsListResult(ok=False, error=_tool_error_from_api(exc))
    except ValidationError:
        return ClientsListResult(ok=False, error=_internal_schema_error())


def _tool_error_from_api(exc: DnaApiError) -> ToolErrorOut:
    details = _sanitize_details(exc.details)
    return ToolErrorOut(
        code=exc.code,
        message=exc.message,
        http_status=exc.http_status,
        details=details,
    )


def _internal_schema_error() -> ToolErrorOut:
    return ToolErrorOut(
        code="internal_schema_error",
        message="Backend returned an unexpected response schema.",
        http_status=500,
        details=None,
    )


def _sanitize_details(details: object) -> dict[str, object] | list[object] | str | None:
    if isinstance(details, dict):
        return cast(dict[str, object], details)
    if isinstance(details, list):
        return cast(list[object], details)
    if isinstance(details, str):
        return details
    return None

from __future__ import annotations

from datetime import date, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.mcp.client import DnaApiClient
from app.mcp.schemas import (
    ProjectsListIn,
    TimesheetEntriesListIn,
    TimesheetEntryCreateIn,
    TimesheetEntryDeleteIn,
    TimesheetEntryUpdateIn,
    TimesheetWeekSubmitIn,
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
from tests.admin_jwt import make_admin_jwt
from tests.utils import seed_activity, seed_client, seed_project, seed_user_with_email

TEST_EMAIL = "mcp-user@dna.example.com"
TEST_NAME = "MCP User"


async def _seed(session: AsyncSession) -> int:
    await seed_user_with_email(session, TEST_EMAIL, TEST_NAME, "employee")
    client = await seed_client(session, "MCP Client")
    project = await seed_project(session, client)
    await seed_activity(session)
    await session.commit()
    return project.id


async def _login(client: AsyncClient) -> tuple[str, str]:
    response = await client.post(
        "/api/admin/impersonate",
        headers={"Authorization": f"Bearer {make_admin_jwt()}"},
        json={"email": TEST_EMAIL, "full_name": TEST_NAME},
    )
    assert response.status_code == 200
    csrf = response.json()["csrf"]
    session_cookie = client.cookies.get("ts_session")
    assert isinstance(session_cookie, str) and session_cookie != ""
    return session_cookie, csrf


def _week_start(value: date) -> date:
    return value - timedelta(days=value.weekday())


async def test_mcp_tools_core_flow(client: AsyncClient, db_session: AsyncSession) -> None:
    project_id = await _seed(db_session)
    session_cookie, csrf = await _login(client)
    api = DnaApiClient(
        base_url="http://test",
        session_cookie=session_cookie,
        csrf_token=csrf,
        http_client=client,
    )

    clients_result = await clients_list(api)
    assert clients_result.ok is True
    assert len(clients_result.clients) >= 1

    projects_result = await projects_list(api, ProjectsListIn())
    assert projects_result.ok is True
    assert any(project.id == project_id for project in projects_result.projects)

    create_result = await timesheet_entry_create(
        api,
        TimesheetEntryCreateIn(
            project_id=project_id,
            activity_id=None,
            work_date=date.today(),
            minutes=60,
            description="MCP create",
        ),
    )
    assert create_result.ok is True
    assert create_result.entry is not None
    entry_id = create_result.entry.id

    update_result = await timesheet_entry_update(
        api,
        TimesheetEntryUpdateIn(entry_id=entry_id, minutes=90),
    )
    assert update_result.ok is True
    assert update_result.entry is not None
    assert update_result.entry.minutes == 90

    list_result = await timesheet_entries_list(
        api, TimesheetEntriesListIn(from_date=date.today(), to_date=date.today())
    )
    assert list_result.ok is True
    assert any(entry.id == entry_id for entry in list_result.entries)

    delete_result = await timesheet_entry_delete(api, TimesheetEntryDeleteIn(entry_id=entry_id))
    assert delete_result.ok is True
    assert delete_result.result is not None
    assert delete_result.result.status == "deleted"

    submit_date = date.today() - timedelta(days=7)
    submitted_entry = await timesheet_entry_create(
        api,
        TimesheetEntryCreateIn(
            project_id=project_id,
            activity_id=None,
            work_date=submit_date,
            minutes=30,
            description="Submit me",
        ),
    )
    assert submitted_entry.ok is True
    week_start = _week_start(submit_date)

    week_result = await timesheet_week_submit(api, TimesheetWeekSubmitIn(week_start=week_start))
    assert week_result.ok is True
    assert week_result.week is not None
    assert week_result.week.status == "submitted"


async def test_mcp_tools_return_errors(client: AsyncClient, db_session: AsyncSession) -> None:
    project_id = await _seed(db_session)
    session_cookie, csrf = await _login(client)
    api = DnaApiClient(
        base_url="http://test",
        session_cookie=session_cookie,
        csrf_token=csrf,
        http_client=client,
    )

    invalid_result = await timesheet_entry_create(
        api,
        TimesheetEntryCreateIn(
            project_id=project_id,
            activity_id=None,
            work_date=date.today(),
            minutes=1,
            description="valid placeholder",
        ),
    )
    assert invalid_result.ok is True
    assert invalid_result.entry is not None
    entry_id = invalid_result.entry.id

    week_start = _week_start(date.today())
    submit_result = await timesheet_week_submit(api, TimesheetWeekSubmitIn(week_start=week_start))
    assert submit_result.ok is True

    update_after_submit = await timesheet_entry_update(
        api,
        TimesheetEntryUpdateIn(entry_id=entry_id, minutes=10),
    )
    assert update_after_submit.ok is False
    assert update_after_submit.error is not None
    assert update_after_submit.error.code == "week_submitted"
    assert update_after_submit.error.http_status == 400

    unauthorized_api = DnaApiClient(
        base_url="http://test",
        session_cookie="bad-session",
        csrf_token="bad-csrf",
        http_client=client,
    )
    unauthorized_result = await clients_list(unauthorized_api)
    assert unauthorized_result.ok is False
    assert unauthorized_result.error is not None
    assert unauthorized_result.error.http_status == 401

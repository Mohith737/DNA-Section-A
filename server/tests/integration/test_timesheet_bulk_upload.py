from __future__ import annotations

from datetime import date, timedelta
from typing import cast

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Project, TimesheetStatus, TimesheetWeek
from tests.admin_jwt import make_admin_jwt
from tests.utils import seed_client, seed_project, seed_user


async def _login(client: AsyncClient) -> dict[str, str]:
    resp = await client.post(
        "/api/admin/impersonate",
        headers={"Authorization": f"Bearer {make_admin_jwt()}"},
        json={"email": "intern@dna.example.com", "full_name": "Intern User"},
    )
    assert resp.status_code == 200
    csrf = resp.json()["csrf"]
    return {"X-CSRF-Token": csrf}


async def _seed_user_and_project(session: AsyncSession) -> Project:
    await seed_user(session)
    client = await seed_client(session)
    project = await seed_project(session, client)
    await session.commit()
    return project


def _week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


async def _entries_for_today(
    client: AsyncClient, headers: dict[str, str]
) -> list[dict[str, object]]:
    return await _entries_for_date(client, headers, date.today())


async def _entries_for_date(
    client: AsyncClient,
    headers: dict[str, str],
    work_date: date,
) -> list[dict[str, object]]:
    day = work_date.isoformat()
    resp = await client.get(f"/api/v1/timesheets/entries?from={day}&to={day}", headers=headers)
    assert resp.status_code == 200
    return cast(list[dict[str, object]], resp.json())


async def test_bulk_upload_success_creates_all(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    project = await _seed_user_and_project(db_session)
    headers = await _login(client)
    today = date.today().isoformat()

    csv_body = (
        "project,date,hours,minutes,description\n"
        f"{project.id},{today},1,30,ID row\n"
        f"{project.id},{today},0,45,Second ID row\n"
    )
    resp = await client.post(
        "/api/v1/timesheets/entries/bulk-upload",
        headers=headers,
        files={"file": ("entries.csv", csv_body.encode("utf-8"), "text/csv")},
    )

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["created_count"] == 2
    assert len(payload["entries"]) == 2
    assert payload["entries"][0]["minutes"] == 90
    assert payload["entries"][1]["minutes"] == 45

    entries = await _entries_for_today(client, headers)
    assert len(entries) == 2


async def test_bulk_upload_unknown_project_returns_row_error_and_creates_none(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_user_and_project(db_session)
    headers = await _login(client)
    work_date = date.today() - timedelta(days=7)
    before_count = len(await _entries_for_date(client, headers, work_date))

    csv_body = f"project,date,hours,minutes\nUnknown Project,{work_date.isoformat()},1,0\n"
    resp = await client.post(
        "/api/v1/timesheets/entries/bulk-upload",
        headers=headers,
        files={"file": ("entries.csv", csv_body.encode("utf-8"), "text/csv")},
    )

    assert resp.status_code == 422
    payload = resp.json()
    assert payload["error"]["code"] == "bulk_validation_failed"
    assert payload["file_errors"] == []
    assert payload["rows"][0]["row_number"] == 2
    assert payload["rows"][0]["errors"][0]["field"] == "project"

    after_count = len(await _entries_for_date(client, headers, work_date))
    assert after_count == before_count


async def test_bulk_upload_bad_date_returns_row_error_and_creates_none(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    project = await _seed_user_and_project(db_session)
    headers = await _login(client)
    work_date = date.today() - timedelta(days=8)
    before_count = len(await _entries_for_date(client, headers, work_date))

    csv_body = (
        "project,date,hours,minutes\n"
        f"{project.id},{work_date.year}/{work_date.month:02d}/{work_date.day:02d},1,10\n"
    )
    resp = await client.post(
        "/api/v1/timesheets/entries/bulk-upload",
        headers=headers,
        files={"file": ("entries.csv", csv_body.encode("utf-8"), "text/csv")},
    )

    assert resp.status_code == 422
    payload = resp.json()
    assert payload["file_errors"] == []
    assert payload["rows"][0]["errors"][0]["field"] == "date"

    after_count = len(await _entries_for_date(client, headers, work_date))
    assert after_count == before_count


async def test_bulk_upload_invalid_hours_minutes_returns_row_error_and_creates_none(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    project = await _seed_user_and_project(db_session)
    headers = await _login(client)
    work_date = date.today() - timedelta(days=9)
    before_count = len(await _entries_for_date(client, headers, work_date))

    csv_body = f"project,date,hours,minutes\n{project.id},{work_date.isoformat()},-1,70\n"
    resp = await client.post(
        "/api/v1/timesheets/entries/bulk-upload",
        headers=headers,
        files={"file": ("entries.csv", csv_body.encode("utf-8"), "text/csv")},
    )

    assert resp.status_code == 422
    payload = resp.json()
    assert payload["file_errors"] == []
    row_errors = payload["rows"][0]["errors"]
    fields = {error["field"] for error in row_errors}
    assert "hours" in fields
    assert "minutes" in fields

    after_count = len(await _entries_for_date(client, headers, work_date))
    assert after_count == before_count


async def test_bulk_upload_missing_headers_returns_file_errors_and_creates_none(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    project = await _seed_user_and_project(db_session)
    headers = await _login(client)
    work_date = date.today() - timedelta(days=10)
    before_count = len(await _entries_for_date(client, headers, work_date))

    csv_body = f"project,date,hours\n{project.id},{work_date.isoformat()},1\n"
    resp = await client.post(
        "/api/v1/timesheets/entries/bulk-upload",
        headers=headers,
        files={"file": ("entries.csv", csv_body.encode("utf-8"), "text/csv")},
    )

    assert resp.status_code == 422
    payload = resp.json()
    assert isinstance(payload["file_errors"], list)
    assert isinstance(payload["rows"], list)
    assert payload["file_errors"] != []
    assert payload["rows"] == []

    after_count = len(await _entries_for_date(client, headers, work_date))
    assert after_count == before_count


async def test_bulk_upload_submitted_week_returns_row_error_and_creates_none(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    project = await _seed_user_and_project(db_session)
    headers = await _login(client)

    user = await seed_user(db_session)
    today = date.today() - timedelta(days=21)
    before_count = len(await _entries_for_date(client, headers, today))
    week = TimesheetWeek(
        user_id=user.id,
        week_start=_week_start(today),
        status=TimesheetStatus.submitted,
    )
    db_session.add(week)
    await db_session.commit()

    csv_body = f"project,date,hours,minutes\n{project.id},{today.isoformat()},1,0\n"
    resp = await client.post(
        "/api/v1/timesheets/entries/bulk-upload",
        headers=headers,
        files={"file": ("entries.csv", csv_body.encode("utf-8"), "text/csv")},
    )

    assert resp.status_code == 422
    payload = resp.json()
    assert payload["file_errors"] == []
    assert any(error["message"] == "Week is submitted" for error in payload["rows"][0]["errors"])

    after_count = len(await _entries_for_date(client, headers, today))
    assert after_count == before_count


async def test_bulk_upload_parses_bom_trims_whitespace_skips_empty_rows(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    project = await _seed_user_and_project(db_session)
    headers = await _login(client)
    work_date = date.today() - timedelta(days=28)

    csv_body = (
        "\ufeffproject,date,hours,minutes,description\n"
        "\n"
        f"  {project.id}  , {work_date.isoformat()} , 0 , 30 ,  Trimmed row  \n"
        "\n"
    )
    resp = await client.post(
        "/api/v1/timesheets/entries/bulk-upload",
        headers=headers,
        files={"file": ("entries.csv", csv_body.encode("utf-8"), "text/csv")},
    )

    assert resp.status_code == 200
    payload = resp.json()
    assert payload["created_count"] == 1
    assert payload["entries"][0]["description"] == "Trimmed row"


async def test_bulk_upload_ambiguous_project_name_returns_error(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await seed_user(db_session)
    first_client = await seed_client(db_session, name="Acme A")
    second_client = await seed_client(db_session, name="Acme B")
    db_session.add(Project(client_id=first_client.id, name="Shared Name", is_active=True))
    db_session.add(Project(client_id=second_client.id, name="Shared Name", is_active=True))
    await db_session.commit()
    headers = await _login(client)
    today = date.today().isoformat()

    csv_body = f"project,date,hours,minutes\nshared name,{today},1,0\n"
    resp = await client.post(
        "/api/v1/timesheets/entries/bulk-upload",
        headers=headers,
        files={"file": ("entries.csv", csv_body.encode("utf-8"), "text/csv")},
    )

    assert resp.status_code == 422
    payload = resp.json()
    assert payload["file_errors"] == []
    assert payload["rows"][0]["errors"][0]["message"] == "Project name is ambiguous; use ID"

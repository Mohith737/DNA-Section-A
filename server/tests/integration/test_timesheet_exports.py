from __future__ import annotations

import csv
from datetime import date, timedelta
from io import StringIO

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.services import timesheets as timesheet_service
from tests.admin_jwt import make_admin_jwt
from tests.utils import seed_activity, seed_client, seed_project, seed_user


async def _seed(session: AsyncSession) -> tuple[int, int, int]:
    user = await seed_user(session)
    client = await seed_client(session)
    project = await seed_project(session, client)
    activity = await seed_activity(session, "Training")
    await session.commit()
    return user.id, project.id, activity.id


async def _login(client: AsyncClient) -> dict[str, str]:
    resp = await client.post(
        "/api/admin/impersonate",
        headers={"Authorization": f"Bearer {make_admin_jwt()}"},
        json={"email": "intern@dna.example.com", "full_name": "Intern User"},
    )
    assert resp.status_code == 200
    csrf = resp.json()["csrf"]
    return {"X-CSRF-Token": csrf}


async def test_timesheet_export_csv(client: AsyncClient, db_session: AsyncSession) -> None:
    user_id, project_id, activity_id = await _seed(db_session)
    headers = await _login(client)

    today = date.today()
    recent_date = today - timedelta(days=1)
    older_date = today - timedelta(days=8)

    await timesheet_service.create_entry(
        db_session, user_id, project_id, None, recent_date, 90, "Recent work"
    )
    await timesheet_service.create_entry(
        db_session, user_id, None, activity_id, older_date, 60, "Older work"
    )

    older_week_start = older_date - timedelta(days=older_date.weekday())
    await timesheet_service.submit_week(db_session, user_id, older_week_start)

    resp = await client.get(
        f"/api/v1/timesheets/entries/export?from={older_date.isoformat()}&to={recent_date.isoformat()}",
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/csv")

    reader = csv.DictReader(StringIO(resp.text))
    rows = list(reader)
    assert reader.fieldnames == [
        "Date",
        "Type",
        "Name",
        "Hours",
        "Minutes",
        "Description",
        "Week Status",
    ]
    assert len(rows) == 2
    assert rows[0]["Date"] == older_date.isoformat()
    assert rows[0]["Type"] == "activity"
    assert rows[0]["Name"] == "Training"
    assert rows[0]["Hours"] == "1.00"
    assert rows[0]["Minutes"] == "60"
    assert rows[0]["Description"] == "Older work"
    assert rows[0]["Week Status"] == "submitted"

    assert rows[1]["Date"] == recent_date.isoformat()
    assert rows[1]["Type"] == "project"
    assert rows[1]["Name"] == "Acme Implementation"
    assert rows[1]["Hours"] == "1.50"
    assert rows[1]["Minutes"] == "90"
    assert rows[1]["Description"] == "Recent work"
    assert rows[1]["Week Status"] == "draft"

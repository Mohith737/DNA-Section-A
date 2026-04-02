from __future__ import annotations

from datetime import date, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.admin_jwt import make_admin_jwt
from tests.utils import seed_activity, seed_client, seed_project, seed_user_with_email

TEST_EMAIL = "timesheet@dna.example.com"
TEST_NAME = "Timesheet User"


def _week_start(day: date) -> date:
    weekday = day.weekday()
    return day - timedelta(days=weekday)


async def _seed(session: AsyncSession) -> None:
    await seed_user_with_email(session, TEST_EMAIL, TEST_NAME, "employee")
    client = await seed_client(session)
    await seed_project(session, client)
    await seed_activity(session)
    await session.commit()


async def _login(client: AsyncClient) -> dict[str, str]:
    resp = await client.post(
        "/api/admin/impersonate",
        headers={"Authorization": f"Bearer {make_admin_jwt()}"},
        json={"email": TEST_EMAIL, "full_name": TEST_NAME},
    )
    assert resp.status_code == 200
    csrf = resp.json()["csrf"]
    return {"X-CSRF-Token": csrf}


async def test_projects_and_timesheets(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed(db_session)
    headers = await _login(client)

    resp = await client.get("/api/v1/projects", headers=headers)
    assert resp.status_code == 200

    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers=headers,
        json={
            "project_id": 1,
            "work_date": date.today().isoformat(),
            "minutes": 60,
            "description": "Work",
        },
    )
    assert resp.status_code == 200
    entry_id = resp.json()["id"]

    resp = await client.get(f"/api/v1/timesheets/entries/{entry_id}", headers=headers)
    assert resp.status_code == 200

    resp = await client.patch(
        f"/api/v1/timesheets/entries/{entry_id}", headers=headers, json={"minutes": 90}
    )
    assert resp.status_code == 200

    resp = await client.delete(f"/api/v1/timesheets/entries/{entry_id}", headers=headers)
    assert resp.status_code == 200

    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers=headers,
        json={
            "activity_id": 1,
            "work_date": date.today().isoformat(),
            "minutes": 30,
            "description": "Training",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["activity_id"] == 1
    assert resp.json()["project_id"] is None


async def test_projects_not_found(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed(db_session)
    headers = await _login(client)

    resp = await client.get("/api/v1/projects/999", headers=headers)
    assert resp.status_code == 404


async def test_timesheets_invalid_minutes(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed(db_session)
    headers = await _login(client)

    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers=headers,
        json={
            "project_id": 1,
            "work_date": date.today().isoformat(),
            "minutes": 0,
            "description": "Bad",
        },
    )
    assert resp.status_code == 422


async def test_timesheets_requires_exactly_one_target(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers=headers,
        json={
            "work_date": date.today().isoformat(),
            "minutes": 30,
            "description": "Missing target",
        },
    )
    assert resp.status_code == 422

    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers=headers,
        json={
            "project_id": 1,
            "activity_id": 1,
            "work_date": date.today().isoformat(),
            "minutes": 30,
            "description": "Both targets",
        },
    )
    assert resp.status_code == 422


async def test_timesheets_entries_across_week_ranges(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    base_week_start = _week_start(date.today()) - timedelta(days=56)
    prev_week_start = base_week_start
    week_start = base_week_start + timedelta(days=7)
    prev_week_end = prev_week_start + timedelta(days=6)

    await client.post(
        "/api/v1/timesheets/entries",
        headers=headers,
        json={
            "project_id": 1,
            "work_date": prev_week_start.isoformat(),
            "minutes": 60,
            "description": "Prev week entry",
        },
    )
    await client.post(
        "/api/v1/timesheets/entries",
        headers=headers,
        json={
            "project_id": 1,
            "work_date": week_start.isoformat(),
            "minutes": 30,
            "description": "Current week entry",
        },
    )

    resp = await client.get(
        f"/api/v1/timesheets/entries?from={prev_week_start.isoformat()}&to={prev_week_end.isoformat()}",
        headers=headers,
    )
    assert resp.status_code == 200
    assert {row["description"] for row in resp.json()} == {"Prev week entry"}

    period_end = (week_start + timedelta(days=6)).isoformat()
    resp = await client.get(
        f"/api/v1/timesheets/entries?from={prev_week_start.isoformat()}&to={period_end}",
        headers=headers,
    )
    assert resp.status_code == 200
    assert {row["description"] for row in resp.json()} == {
        "Prev week entry",
        "Current week entry",
    }


async def test_editing_draft_past_week_allowed(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    past_week_start = _week_start(date.today()) - timedelta(days=7)
    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers=headers,
        json={
            "project_id": 1,
            "work_date": past_week_start.isoformat(),
            "minutes": 60,
            "description": "Draft past week",
        },
    )
    assert resp.status_code == 200
    entry_id = resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/timesheets/entries/{entry_id}",
        headers=headers,
        json={"minutes": 90},
    )
    assert resp.status_code == 200


async def test_editing_submitted_past_week_rejected(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    past_week_start = _week_start(date.today()) - timedelta(days=21)
    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers=headers,
        json={
            "project_id": 1,
            "work_date": past_week_start.isoformat(),
            "minutes": 60,
            "description": "Submitted past week",
        },
    )
    assert resp.status_code == 200
    entry_id = resp.json()["id"]

    resp = await client.post(
        f"/api/v1/timesheets/weeks/{past_week_start.isoformat()}/submit",
        headers=headers,
    )
    assert resp.status_code == 200

    resp = await client.patch(
        f"/api/v1/timesheets/entries/{entry_id}",
        headers=headers,
        json={"minutes": 120},
    )
    assert resp.status_code == 400


async def test_empty_week_returns_draft_and_empty_entries(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed(db_session)
    headers = await _login(client)

    week_start = _week_start(date.today()) - timedelta(days=365)
    week_end = week_start + timedelta(days=6)

    resp = await client.get(
        f"/api/v1/timesheets/entries?from={week_start.isoformat()}&to={week_end.isoformat()}",
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json() == []

    resp = await client.get(
        f"/api/v1/timesheets/weeks?from={week_start.isoformat()}&to={week_end.isoformat()}",
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json() == []


async def test_submit_future_week_rejected(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed(db_session)
    headers = await _login(client)

    current_week_start = _week_start(date.today())
    future_week_start = current_week_start + timedelta(days=7)

    resp = await client.post(
        f"/api/v1/timesheets/weeks/{future_week_start.isoformat()}/submit",
        headers=headers,
    )
    assert resp.status_code == 400

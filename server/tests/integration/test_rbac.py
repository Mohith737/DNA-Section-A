from __future__ import annotations

from datetime import date, timedelta

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from tests.admin_jwt import make_admin_jwt
from tests.utils import seed_client, seed_project, seed_user_with_email


async def _seed_users(session: AsyncSession) -> None:
    employee = await seed_user_with_email(
        session, "employee@dna.example.com", "Employee User", "employee"
    )
    manager = await seed_user_with_email(
        session, "manager@dna.example.com", "Manager User", "manager"
    )
    await seed_user_with_email(session, "hr@dna.example.com", "HR User", "hr")
    await seed_user_with_email(session, "admin@dna.example.com", "Admin User", "admin")
    employee.manager_id = manager.id
    await session.commit()


async def _login(client: AsyncClient, email: str) -> dict[str, str]:
    resp = await client.post(
        "/api/admin/impersonate",
        headers={"Authorization": f"Bearer {make_admin_jwt()}"},
        json={"email": email, "full_name": email.split("@")[0].title()},
    )
    assert resp.status_code == 200
    csrf = resp.json()["csrf"]
    return {"X-CSRF-Token": csrf}


async def _seed_clients_and_projects(session: AsyncSession) -> None:
    client = await seed_client(session, "Acme")
    await seed_project(session, client)
    await session.commit()


async def _get_user_id(session: AsyncSession, email: str) -> int:
    result = await session.execute(select(User.id).where(User.email == email))
    return int(result.scalar_one())


async def test_employee_cannot_manage_clients_or_projects(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_users(db_session)
    headers = await _login(client, "employee@dna.example.com")

    resp = await client.post("/api/v1/clients", headers=headers, json={"name": "employee-client"})
    assert resp.status_code == 403

    resp = await client.post(
        "/api/v1/projects",
        headers=headers,
        json={"client_id": 1, "name": "employee-project", "is_active": True},
    )
    assert resp.status_code == 403

    resp = await client.post(
        "/api/v1/activities",
        headers=headers,
        json={"name": "Employee Activity", "is_active": True},
    )
    assert resp.status_code == 403


async def test_admin_can_manage_clients_and_projects(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_users(db_session)
    headers = await _login(client, "admin@dna.example.com")

    resp = await client.post("/api/v1/clients", headers=headers, json={"name": "admin-client"})
    assert resp.status_code == 200
    client_id = resp.json()["id"]

    resp = await client.post(
        "/api/v1/projects",
        headers=headers,
        json={"client_id": client_id, "name": "New Project", "is_active": True},
    )
    assert resp.status_code == 200

    resp = await client.post(
        "/api/v1/activities",
        headers=headers,
        json={"name": "New Activity", "is_active": True},
    )
    assert resp.status_code == 200


async def test_manager_can_approve_submitted_week(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_users(db_session)
    await _seed_clients_and_projects(db_session)

    today = date.today()
    week_start_date = today - timedelta(days=today.weekday())
    employee_headers = await _login(client, "employee@dna.example.com")
    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers=employee_headers,
        json={
            "project_id": 1,
            "work_date": today.isoformat(),
            "minutes": 60,
            "description": "Work",
        },
    )
    assert resp.status_code == 200

    week_start = week_start_date.isoformat()
    resp = await client.post(
        f"/api/v1/timesheets/weeks/{week_start}/submit", headers=employee_headers
    )
    assert resp.status_code == 200

    manager_headers = await _login(client, "manager@dna.example.com")
    resp = await client.get(
        (
            f"/api/v1/timesheets/weeks?"
            f"from={week_start}&"
            f"to={week_start}&"
            f"user_id={await _get_user_id(db_session, 'employee@dna.example.com')}"
        ),
        headers=manager_headers,
    )

    assert resp.status_code == 200
    week_id = resp.json()[0]["id"]

    resp = await client.post(f"/api/v1/timesheets/weeks/{week_id}/approve", headers=manager_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"


async def test_hr_report_access(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_users(db_session)
    await _seed_clients_and_projects(db_session)

    employee_headers = await _login(client, "employee@dna.example.com")

    today = date.today().isoformat()

    resp = await client.get(
        f"/api/v1/reports/timesheets?from={today}&to={today}", headers=employee_headers
    )
    assert resp.status_code == 403

    hr_headers = await _login(client, "hr@dna.example.com")
    resp = await client.get(
        f"/api/v1/reports/timesheets?from={today}&to={today}", headers=hr_headers
    )
    assert resp.status_code == 200


async def test_manager_team_report_access(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_users(db_session)
    await _seed_clients_and_projects(db_session)

    employee_headers = await _login(client, "employee@dna.example.com")
    report_day = (date.today() - timedelta(days=14)).isoformat()

    resp = await client.post(
        "/api/v1/timesheets/entries",
        headers=employee_headers,
        json={
            "project_id": 1,
            "work_date": report_day,
            "minutes": 60,
            "description": "Team report seed",
        },
    )
    assert resp.status_code == 200

    resp = await client.get(
        f"/api/v1/reports/timesheets/team?from={report_day}&to={report_day}",
        headers=employee_headers,
    )
    assert resp.status_code == 403

    hr_headers = await _login(client, "hr@dna.example.com")
    resp = await client.get(
        f"/api/v1/reports/timesheets/team?from={report_day}&to={report_day}",
        headers=hr_headers,
    )
    assert resp.status_code == 403

    manager_headers = await _login(client, "manager@dna.example.com")
    resp = await client.get(
        f"/api/v1/reports/timesheets/team?from={report_day}&to={report_day}",
        headers=manager_headers,
    )
    assert resp.status_code == 200
    rows = resp.json()
    assert len(rows) == 1
    assert rows[0]["email"] == "employee@dna.example.com"
    assert rows[0]["total_minutes"] == 60


async def test_admin_can_manage_users(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_users(db_session)
    employee_headers = await _login(client, "employee@dna.example.com")

    resp = await client.get("/api/v1/users", headers=employee_headers)
    assert resp.status_code == 403

    admin_headers = await _login(client, "admin@dna.example.com")
    resp = await client.get("/api/v1/users", headers=admin_headers)
    assert resp.status_code == 200
    user_id = resp.json()[0]["id"]

    resp = await client.patch(
        f"/api/v1/users/{user_id}", headers=admin_headers, json={"role": "manager"}
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "manager"

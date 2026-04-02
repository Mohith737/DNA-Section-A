from __future__ import annotations

from datetime import date

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Client, Project, TimesheetEntry, TimesheetStatus, TimesheetWeek
from tests.admin_jwt import make_admin_jwt
from tests.utils import seed_user_with_email


async def _login(client: AsyncClient, email: str) -> dict[str, str]:
    resp = await client.post(
        "/api/admin/impersonate",
        headers={"Authorization": f"Bearer {make_admin_jwt()}"},
        json={"email": email, "full_name": email.split("@")[0].title()},
    )
    assert resp.status_code == 200
    csrf = resp.json()["csrf"]
    return {"X-CSRF-Token": csrf}


async def _seed_data(session: AsyncSession) -> None:
    manager = await seed_user_with_email(
        session, "manager-reports@dna.example.com", "Reports Manager", "manager"
    )
    employee = await seed_user_with_email(
        session, "employee-reports@dna.example.com", "Reports Employee", "employee"
    )
    employee.manager_id = manager.id

    client = Client(name="Client A", is_active=True)
    session.add(client)
    await session.flush()

    billable = Project(
        client_id=client.id,
        name="Billable Project",
        is_active=True,
        is_billable=True,
    )
    non_billable = Project(
        client_id=client.id,
        name="Internal Project",
        is_active=True,
        is_billable=False,
    )
    session.add_all([billable, non_billable])
    await session.flush()

    session.add_all(
        [
            TimesheetEntry(
                user_id=employee.id,
                project_id=billable.id,
                work_date=date(2026, 1, 13),
                minutes=120,
                description="Client work",
            ),
            TimesheetEntry(
                user_id=employee.id,
                project_id=non_billable.id,
                work_date=date(2026, 1, 14),
                minutes=60,
                description="Internal",
            ),
            TimesheetEntry(
                user_id=employee.id,
                project_id=billable.id,
                work_date=date(2026, 1, 20),
                minutes=180,
                description="Client work",
            ),
        ]
    )
    session.add(
        TimesheetWeek(
            user_id=employee.id,
            week_start=date(2026, 1, 12),
            status=TimesheetStatus.submitted,
        )
    )
    await session.commit()


async def test_reports_endpoints_return_expected_shapes(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_data(db_session)
    query = "from=2026-01-12&to=2026-01-25"
    employee_headers = await _login(client, "employee-reports@dna.example.com")

    personal = await client.get(f"/api/v1/reports/personal?{query}", headers=employee_headers)
    assert personal.status_code == 200
    personal_json = personal.json()
    assert personal_json["logged_minutes"] == 360
    assert personal_json["billable_minutes"] == 300
    assert personal_json["non_billable_minutes"] == 60
    assert personal_json["expected_minutes"] > 0

    projects = await client.get(f"/api/v1/reports/projects?{query}", headers=employee_headers)
    assert projects.status_code == 200
    projects_json = projects.json()
    assert len(projects_json) == 2
    assert {row["project_name"] for row in projects_json} == {
        "Billable Project",
        "Internal Project",
    }

    clients = await client.get(f"/api/v1/reports/clients?{query}", headers=employee_headers)
    assert clients.status_code == 200
    clients_json = clients.json()
    assert len(clients_json) == 1
    assert clients_json[0]["client_name"] == "Client A"
    assert clients_json[0]["total_minutes"] == 360

    trends = await client.get(f"/api/v1/reports/trends?{query}", headers=employee_headers)
    assert trends.status_code == 200
    trends_json = trends.json()
    assert len(trends_json) == 2
    assert trends_json[0]["week_start"] == "2026-01-12"

    manager_headers = await _login(client, "manager-reports@dna.example.com")
    team = await client.get(
        f"/api/v1/reports/team?{query}&scope=team",
        headers=manager_headers,
    )
    assert team.status_code == 200
    team_json = team.json()
    assert len(team_json) == 1
    assert team_json[0]["email"] == "employee-reports@dna.example.com"
    assert team_json[0]["missing_weeks"] >= 1

    missing = await client.get(
        f"/api/v1/reports/missing-timesheets?{query}&scope=team",
        headers=manager_headers,
    )
    assert missing.status_code == 200
    missing_json = missing.json()
    assert len(missing_json) == 1
    assert missing_json[0]["email"] == "employee-reports@dna.example.com"
    assert "2026-01-19" in missing_json[0]["missing_week_starts"]

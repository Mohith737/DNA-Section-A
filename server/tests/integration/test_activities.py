from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.admin_jwt import make_admin_jwt
from tests.utils import seed_user_with_email


async def _seed_users(session: AsyncSession) -> None:
    await seed_user_with_email(session, "employee@dna.example.com", "Employee User", "employee")
    await seed_user_with_email(session, "admin@dna.example.com", "Admin User", "admin")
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


async def test_activity_crud(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_users(db_session)
    admin_headers = await _login(client, "admin@dna.example.com")

    resp = await client.post(
        "/api/v1/activities",
        headers=admin_headers,
        json={"name": "Interview", "is_active": True},
    )
    assert resp.status_code == 200
    activity_id = resp.json()["id"]

    resp = await client.get(f"/api/v1/activities/{activity_id}", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Interview"

    resp = await client.patch(
        f"/api/v1/activities/{activity_id}",
        headers=admin_headers,
        json={"name": "Interview Loop", "is_active": False},
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Interview Loop"
    assert resp.json()["is_active"] is False

    resp = await client.get("/api/v1/activities", headers=admin_headers)
    assert resp.status_code == 200
    assert any(row["id"] == activity_id for row in resp.json())


async def test_activity_list_accessible_to_employee(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_users(db_session)
    admin_headers = await _login(client, "admin@dna.example.com")
    await client.post(
        "/api/v1/activities",
        headers=admin_headers,
        json={"name": "Training", "is_active": True},
    )

    employee_headers = await _login(client, "employee@dna.example.com")
    resp = await client.get("/api/v1/activities", headers=employee_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1

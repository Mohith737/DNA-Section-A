from __future__ import annotations

from datetime import date

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.admin_jwt import make_admin_jwt
from tests.utils import seed_user_with_email


async def _login(client: AsyncClient, email: str) -> dict[str, str]:
    resp = await client.post(
        "/api/admin/impersonate",
        headers={"Authorization": f"Bearer {make_admin_jwt()}"},
        json={"email": email, "full_name": email.split("@")[0].title()},
    )
    assert resp.status_code == 200
    return {"X-CSRF-Token": resp.json()["csrf"]}


async def _seed_users(session: AsyncSession) -> None:
    manager = await seed_user_with_email(
        session, "manager-scope@dna.example.com", "Scope Manager", "manager"
    )
    employee = await seed_user_with_email(
        session, "employee-scope@dna.example.com", "Scope Employee", "employee"
    )
    employee.manager_id = manager.id
    await seed_user_with_email(session, "hr-scope@dna.example.com", "Scope HR", "hr")
    await seed_user_with_email(session, "admin-scope@dna.example.com", "Scope Admin", "admin")
    await session.commit()


async def test_reports_permissions_and_scope(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_users(db_session)
    employee_headers = await _login(client, "employee-scope@dna.example.com")
    today = date.today().isoformat()
    query = f"from={today}&to={today}"

    for endpoint in ("personal", "projects", "clients", "trends"):
        resp = await client.get(
            f"/api/v1/reports/{endpoint}?{query}",
            headers=employee_headers,
        )
        assert resp.status_code == 200

    for endpoint in ("team", "missing-timesheets"):
        resp = await client.get(
            f"/api/v1/reports/{endpoint}?{query}",
            headers=employee_headers,
        )
        assert resp.status_code == 403

    org_scope = await client.get(
        f"/api/v1/reports/personal?{query}&scope=org",
        headers=await _login(client, "manager-scope@dna.example.com"),
    )
    assert org_scope.status_code == 403

    team_scope = await client.get(
        f"/api/v1/reports/personal?{query}&scope=team",
        headers=await _login(client, "manager-scope@dna.example.com"),
    )
    assert team_scope.status_code == 200

    for endpoint in ("team", "missing-timesheets"):
        resp = await client.get(
            f"/api/v1/reports/{endpoint}?{query}",
            headers=await _login(client, "hr-scope@dna.example.com"),
        )
        assert resp.status_code == 403

    for endpoint in ("team", "missing-timesheets"):
        resp = await client.get(
            f"/api/v1/reports/{endpoint}?{query}&scope=org",
            headers=await _login(client, "admin-scope@dna.example.com"),
        )
        assert resp.status_code == 200

    invalid_scope = await client.get(
        f"/api/v1/reports/personal?{query}&scope=invalid",
        headers=await _login(client, "admin-scope@dna.example.com"),
    )
    assert invalid_scope.status_code == 400

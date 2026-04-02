from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from tests.admin_jwt import make_admin_jwt
from tests.utils import seed_client, seed_user_with_email


async def _seed_user_and_client(session: AsyncSession) -> None:
    await seed_user_with_email(session, "intern@dna.example.com", "Intern User", "employee")
    await seed_user_with_email(session, "admin@dna.example.com", "Admin User", "admin")
    await seed_client(session)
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


async def test_auth_required(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_user_and_client(db_session)

    resp = await client.get("/api/v1/clients")
    assert resp.status_code == 401


async def test_auth_me_returns_null_when_logged_out(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_user_and_client(db_session)

    resp = await client.get("/auth/me")
    assert resp.status_code == 200
    assert resp.json() is None


async def test_auth_me_returns_user_when_logged_in(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_user_and_client(db_session)
    await _login(client, "intern@dna.example.com")

    resp = await client.get("/auth/me")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["email"] == "intern@dna.example.com"
    assert payload["role"] == "employee"


async def test_password_login_bootstraps_fixed_admin_user(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    resp = await client.post(
        "/auth/login/password",
        json={"email": "admin@think41.com", "password": "1234"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["redirect"] == "/admin"
    assert body["csrf"]

    me_resp = await client.get("/auth/me")
    assert me_resp.status_code == 200
    me = me_resp.json()
    assert me["email"] == "admin@think41.com"
    assert me["role"] == "admin"

    result = await db_session.execute(select(User).where(User.email == "admin@think41.com"))
    admin = result.scalar_one_or_none()
    assert admin is not None
    assert admin.role == "admin"
    assert admin.password_hash


async def test_password_login_rejects_invalid_fixed_admin_password(client: AsyncClient) -> None:
    resp = await client.post(
        "/auth/login/password",
        json={"email": "admin@think41.com", "password": "wrong"},
    )
    assert resp.status_code == 401


async def test_clients_happy_path(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_user_and_client(db_session)
    employee_headers = await _login(client, "intern@dna.example.com")

    resp = await client.get("/api/v1/clients", headers=employee_headers)
    assert resp.status_code == 200
    assert resp.json()

    resp = await client.post(
        "/api/v1/clients", headers=employee_headers, json={"name": "client-auth-test"}
    )
    assert resp.status_code == 403

    admin_headers = await _login(client, "admin@dna.example.com")
    resp = await client.post(
        "/api/v1/clients", headers=admin_headers, json={"name": "client-auth-test"}
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "client-auth-test"


async def test_clients_not_found(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_user_and_client(db_session)
    headers = await _login(client, "intern@dna.example.com")

    resp = await client.get("/api/v1/clients/999", headers=headers)
    assert resp.status_code == 404


async def test_admin_create_and_list_users(client: AsyncClient, db_session: AsyncSession) -> None:
    await _seed_user_and_client(db_session)
    token = make_admin_jwt()

    resp = await client.post(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {token}"},
        json={"email": "newuser@dna.example.com", "full_name": "New User"},
    )
    assert resp.status_code == 200
    assert resp.json()["email"] == "newuser@dna.example.com"

    resp = await client.get("/api/admin/users", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    emails = {user["email"] for user in resp.json()}
    assert "newuser@dna.example.com" in emails


async def test_admin_authorization_scheme_is_case_insensitive(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_user_and_client(db_session)
    token = make_admin_jwt()

    resp = await client.post(
        "/api/admin/users",
        headers={"Authorization": f"bearer {token}"},
        json={"email": "casecheck@dna.example.com", "full_name": "Case Check"},
    )
    assert resp.status_code == 200
    assert resp.json()["email"] == "casecheck@dna.example.com"


async def test_admin_rejects_unsupported_authorization_scheme(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    await _seed_user_and_client(db_session)
    token = make_admin_jwt()

    resp = await client.get("/api/admin/users", headers={"Authorization": f"Basic {token}"})
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Unsupported authorization scheme"

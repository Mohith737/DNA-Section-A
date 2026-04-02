"""
Integration tests for API validation.

Tests that the API correctly validates input and returns appropriate
HTTP 422 Unprocessable Entity responses with validation error details.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.admin_jwt import make_admin_jwt
from tests.utils import seed_client, seed_project, seed_user_with_email


async def _seed_user_and_project(session: AsyncSession) -> None:
    """Seed database with test user and project."""
    await seed_user_with_email(session, "intern@dna.example.com", "Intern User", "employee")
    await seed_user_with_email(session, "admin@dna.example.com", "Admin User", "admin")
    client = await seed_client(session)
    await seed_project(session, client)
    await session.commit()


async def _login(client: AsyncClient, email: str) -> dict[str, str]:
    """Admin impersonate and return CSRF header (session cookie is stored in client)."""
    resp = await client.post(
        "/api/admin/impersonate",
        headers={"Authorization": f"Bearer {make_admin_jwt()}"},
        json={"email": email, "full_name": email.split("@")[0].title()},
    )
    assert resp.status_code == 200
    csrf = resp.json()["csrf"]
    return {"X-CSRF-Token": csrf}


@pytest.mark.asyncio
async def test_admin_impersonate_returns_csrf(client: AsyncClient) -> None:
    """Admin impersonate returns csrf token and sets session cookie."""
    response = await client.post(
        "/api/admin/impersonate",
        headers={"Authorization": f"Bearer {make_admin_jwt()}"},
        json={"email": "intern@dna.example.com", "full_name": "Intern User"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "csrf" in data
    assert "ts_session" in response.cookies


@pytest.mark.asyncio
async def test_create_timesheet_invalid_minutes_zero_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that minutes=0 returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "intern@dna.example.com")

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(date.today()),
            "minutes": 0,
            "description": "Test",
        },
        headers=headers,
    )
    assert response.status_code == 422
    assert "minutes" in response.json()["detail"][0]["loc"]


@pytest.mark.asyncio
async def test_create_timesheet_invalid_minutes_negative_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that negative minutes returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "intern@dna.example.com")

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(date.today()),
            "minutes": -10,
            "description": "Test",
        },
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_timesheet_invalid_minutes_too_large_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that minutes > 1440 returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "intern@dna.example.com")

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(date.today()),
            "minutes": 1441,
            "description": "Test",
        },
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_timesheet_invalid_project_id_zero_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that project_id=0 returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "intern@dna.example.com")

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 0,
            "work_date": str(date.today()),
            "minutes": 480,
            "description": "Test",
        },
        headers=headers,
    )
    assert response.status_code == 422
    assert "project_id" in response.json()["detail"][0]["loc"]


@pytest.mark.asyncio
async def test_create_timesheet_future_work_date_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that future work_date returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "intern@dna.example.com")

    future_date = date.today() + timedelta(days=1)
    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(future_date),
            "minutes": 480,
            "description": "Test",
        },
        headers=headers,
    )
    assert response.status_code == 422
    assert "work_date" in response.json()["detail"][0]["loc"]


@pytest.mark.asyncio
async def test_create_timesheet_description_with_leading_space_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that description with leading space returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "intern@dna.example.com")

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(date.today()),
            "minutes": 480,
            "description": " Invalid description",
        },
        headers=headers,
    )
    assert response.status_code == 422
    assert "description" in response.json()["detail"][0]["loc"]


@pytest.mark.asyncio
async def test_create_timesheet_description_too_long_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that description > 500 chars returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "intern@dna.example.com")

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(date.today()),
            "minutes": 480,
            "description": "a" * 501,
        },
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_client_empty_name_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that empty client name returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "admin@dna.example.com")

    response = await client.post(
        "/api/v1/clients",
        json={"name": "", "is_active": True},
        headers=headers,
    )
    assert response.status_code == 422
    assert "name" in response.json()["detail"][0]["loc"]


@pytest.mark.asyncio
async def test_create_client_name_too_long_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that client name > 200 chars returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "admin@dna.example.com")

    response = await client.post(
        "/api/v1/clients",
        json={"name": "a" * 201, "is_active": True},
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_project_invalid_client_id_zero_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that project with client_id=0 returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "admin@dna.example.com")

    response = await client.post(
        "/api/v1/projects",
        json={"client_id": 0, "name": "Test Project", "is_active": True},
        headers=headers,
    )
    assert response.status_code == 422
    assert "client_id" in response.json()["detail"][0]["loc"]


@pytest.mark.asyncio
async def test_create_project_empty_name_returns_422(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that empty project name returns 422."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "admin@dna.example.com")

    response = await client.post(
        "/api/v1/projects",
        json={"client_id": 1, "name": "", "is_active": True},
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_valid_timesheet_entry_passes_validation(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that valid timesheet entry passes validation (may fail at service layer)."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "intern@dna.example.com")

    response = await client.post(
        "/api/v1/timesheets/entries",
        json={
            "project_id": 1,
            "work_date": str(date.today()),
            "minutes": 480,
            "description": "Valid entry",
        },
        headers=headers,
    )
    # Should succeed (timesheet entry created)
    assert response.status_code in [200, 201]


@pytest.mark.asyncio
async def test_valid_project_passes_validation(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    """Test that valid project passes validation."""
    await _seed_user_and_project(db_session)
    headers = await _login(client, "admin@dna.example.com")

    response = await client.post(
        "/api/v1/projects",
        json={"client_id": 1, "name": "Valid Project", "is_active": True},
        headers=headers,
    )
    # Should pass validation (may fail at db layer with duplicate)
    assert response.status_code != 422

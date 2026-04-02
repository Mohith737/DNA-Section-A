from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Activity, Client, Project, User


async def seed_user(session: AsyncSession, role: str = "employee") -> User:
    result = await session.execute(select(User).where(User.email == "intern@dna.example.com"))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(
            email="intern@dna.example.com",
            full_name="Intern User",
            auth_provider="google",
            is_active=True,
            role=role,
        )
        session.add(user)
        await session.flush()
    else:
        if user.role != role:
            user.role = role
            await session.flush()
    return user


async def seed_user_with_email(
    session: AsyncSession, email: str, full_name: str, role: str
) -> User:
    result = await session.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(
            email=email,
            full_name=full_name,
            auth_provider="google",
            is_active=True,
            role=role,
        )
        session.add(user)
        await session.flush()
    else:
        user.full_name = full_name
        if user.role != role:
            user.role = role
            await session.flush()
    return user


async def seed_client(session: AsyncSession, name: str = "Acme") -> Client:
    result = await session.execute(select(Client).where(Client.name == name))
    client = result.scalar_one_or_none()
    if client is None:
        client = Client(name=name, is_active=True)
        session.add(client)
        await session.flush()
    return client


async def seed_project(session: AsyncSession, client: Client) -> Project:
    result = await session.execute(
        select(Project).where(Project.client_id == client.id, Project.name == "Acme Implementation")
    )
    project = result.scalar_one_or_none()
    if project is None:
        project = Project(client_id=client.id, name="Acme Implementation", is_active=True)
        session.add(project)
        await session.flush()
    return project


async def seed_activity(session: AsyncSession, name: str = "Training") -> Activity:
    result = await session.execute(select(Activity).where(Activity.name == name))
    activity = result.scalar_one_or_none()
    if activity is None:
        activity = Activity(name=name, is_active=True)
        session.add(activity)
        await session.flush()
    return activity

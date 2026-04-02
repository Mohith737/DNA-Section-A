# Architecture

## Goals
- Keep a small, production-shaped FastAPI service for DNA (employee portal), currently focused on timesheet tracking.
- Enforce clear module boundaries and low coupling.
- Keep async SQLAlchemy usage end-to-end (no sync DB access).

## Module boundaries (import rules)
- `app/api` depends on `app/services`, `app/auth`, `app/core` only.
- `app/services` depends on `app/db` and `app/core` only.
- `app/db` does not import from `app/api` or `app/services`.
- `app/auth` depends on `app/core` only.

## Layering
- **API layer (`app/api`)**: request/response models, routing, auth dependency wiring.
- **Service layer (`app/services`)**: business rules and orchestration, raises `AppError`/`NotFoundError`.
- **DB layer (`app/db`)**: SQLAlchemy models, async session factory, migrations, seed.
- **Core (`app/core`)**: config, logging, minimal exceptions.

## Auth
- Signed session cookies plus CSRF. `/auth/login/google` initiates Google OAuth; `/auth/oauth/callback` establishes the session cookie and issues a CSRF token (also set as a separate cookie). State-changing requests must send the CSRF token in `X-CSRF-Token`.
- Public routes: `/health` and `/auth/*`. All `/api/v1/*` routes require an authenticated session.

## Async database usage
- Async engine and `AsyncSession` only.
- Services accept `AsyncSession` and run `await`ed SQLAlchemy queries.
- Tests use async engine with SQLite.

## Extension guidance
- New module: add model in `app/db/models.py`, service in `app/services/`, routes in `app/api/routes/`, and wire in `app/api/router.py`.
- Prefer explicit response models with `from_attributes=True` in API layer.


# DNA

DNA is an employee portal for consulting companies. It currently ships with the Timesheet module, and can later expand to leave management, holidays, and other employee-related tracking.

Backend is built using fastapi + sqlalchemy + alembic + postgres or sqlite. Frontend is react 19, typescript, vite, tailwindcss. Authentication is via session cookies. Frontend makes API calls with CSRF protection. Locally, vite proxies api calls so the application is available on http://localhost:5173. In production, it is deployed as a single docker container - the frontend is bundled into the backend docker and fastapi serves the index.html at all frontend urls.

## Data Model
Employees log time against a project. A project belongs to a client. Once a week, the weekly timesheet is submitted. See `server/app/db/models.py` to understand the data model.

## Backend Architecture
Data models are defined in `server/app/core/models.py`. AsyncSession is scoped to a http request. APIs perform validation and call services, and are forbidden from calling db directly.
Services have business logic, validations and read/write to the database.

## Authentication (sessions + CSRF)
- Google Oauth `/auth/login/google` (redirects to Google). Callback `/auth/oauth/callback` sets an HTTP-only session cookie and a CSRF token cookie.
- State-changing requests must send `X-CSRF-Token` header matching the CSRF cookie. `client/src/lib/api.ts` does this automatically.
- All `/api/v1/*` routes require auth; `/health` and `/auth/*` are public.
- Admin test utilities are exposed under `/api/admin/*` and require an admin JWT (RS256) when `ALLOW_IMPERSONATE=true`.
- Admin endpoints only accept emails in `TEST_USER_DOMAIN` (default `dna.example.com`).

## REST APIs
- REST APIs must be fully typed, with well defined schema for requests and responses
- APIs must follow resource conventions with standard verbs. Additional actions can be supported via POST /{resource-name}/{id}/{action} pattern. If an action impacts multiple objects, POST /{resource-name-plural}/{action}

## Module boundaries
- `app/api` depends on `app/services`, `app/auth`, and `app/core` only. Notably, does not depend on `app/db`.
- `app/services` depends on `app/db` and `app/core` only.
- `app/db` does not import from `app/api` or `app/services`.

## Development Workflow
The developer is responsible to start react/vite on 5173 and fastapi on port 8000. If the servers are not up, ask the developer to start it. 
Locally, vite proxies auth and api requests to fastapi. See vite.config.ts. Oauth redirects happen on port 5173.

To test the APIs, use:
`./cli/dna curl <url>`
`./cli/dna curl http://localhost:5173/api/v1/clients`
For local testing with admin JWT impersonation, call `/api/admin/impersonate` to obtain a session + CSRF before hitting `/api/v1/*`.

Playwright E2E setup (client):
Global setup (`client/e2e/setup/admin-auth.ts`) creates a unique test user, then impersonates via `/api/admin/impersonate`, and stores cookies in `client/e2e/.auth/storage-state.json`. It loads the admin private key from `~/.dna/admin_jwt_active.json` (same as the CLI); if missing, set `ADMIN_JWT_PRIVATE_KEY` and `ADMIN_JWT_KID` (used in CI/CD). API base URL defaults to `http://localhost:8000` and can be overridden with `DNA_API_BASE_URL`.

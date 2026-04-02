# Impersonation

Impersonation is a dev-only admin capability that issues a normal session cookie for a test user. It lets you exercise the app and APIs without Google OAuth. The session behaves like any other user session, including CSRF enforcement.

## How It Works
- The server exposes admin endpoints under `/api/admin/*` when `ALLOW_IMPERSONATE=true`.
- Admin endpoints require an RS256 admin JWT. Public keys are configured in `ADMIN_JWT_PUBLIC_KEYS`.
- `POST /api/admin/users` creates or returns a test user (only emails in `TEST_USER_DOMAIN`, default `dna.example.com`).
- `POST /api/admin/impersonate` creates the user (if needed), issues a session cookie, and returns a CSRF token.

## How Playwright Uses It
Playwright global setup (`client/e2e/setup/admin-auth.ts`) does:
1. Load an admin private key.
   - Uses `~/.dna/admin_jwt_active.json` (same as the CLI), or
   - Uses `ADMIN_JWT_PRIVATE_KEY` + `ADMIN_JWT_KID` (CI/CD).
2. Create a unique test user via `POST /api/admin/users`.
3. Impersonate the user via `POST /api/admin/impersonate`.
4. Persist cookies to `client/e2e/.auth/storage-state.json` so tests start authenticated.

If impersonation is disabled, Playwright fails early with a message pointing here.

## Enable Impersonation Locally
1. Create a key pair and register its public key with the server:
   ```bash
   ./cli/dna auth create-key-pair
   ```
   This writes the private key to `~/.dna` and appends the public key to `server/.env`.
2. Ensure `server/.env` has:
   ```
   ALLOW_IMPERSONATE=true
   ADMIN_JWT_PUBLIC_KEYS=[{"kid":"...","key":"..."}]
   ```
3. Restart the FastAPI server.

## Use Impersonation Via CLI
Create a user:
```bash
./cli/dna auth create-user intern@dna.example.com "Intern User"
```

Impersonate and store a session:
```bash
./cli/dna auth impersonate intern@dna.example.com "Intern User"
```

## Test REST APIs with dna curl
Once impersonated, use `dna curl` to call `/api/v1/*`:
```bash
./cli/dna curl http://localhost:5173/api/v1/clients
```

The CLI automatically sends the stored session cookie and CSRF token.

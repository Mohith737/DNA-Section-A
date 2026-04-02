# DNA MCP Server

DNA includes a standalone MCP server so coding agents can operate timesheets through MCP tools instead of direct REST calls.

## What it exposes

Minimum tool set (issue #8):

- `timesheet_entries_list`
- `timesheet_entry_create`
- `timesheet_entry_update`
- `timesheet_entry_delete`
- `timesheet_week_submit`
- `projects_list`
- `clients_list`

Each tool returns JSON with this shape:

- Success: `{ "ok": true, ...data fields... }`
- Error: `{ "ok": false, "error": { "code", "message", "http_status", "details" } }`

## Authentication

The MCP server reuses the existing DNA auth model (session cookie + CSRF token).

Set one of these:

1. Direct env credentials:
- `DNA_MCP_SESSION_COOKIE`
- `DNA_MCP_CSRF_TOKEN`
- optional `DNA_MCP_BASE_URL` (default `http://localhost:5173`)

2. DNA CLI credentials file:
- default: `~/.dna/local.credentials.json`
- or set `DNA_MCP_CREDENTIALS_ENV` (loads `~/.dna/<env>.credentials.json`)
- or set `DNA_MCP_CREDENTIALS_FILE` (explicit file path)

Tip: `./cli/dna auth login` creates the credentials file.

## Run

Start backend first (e.g. FastAPI on `:8000`, Vite proxy on `:5173`), then run MCP:

```bash
cd server
uv run python -m app.mcp
```

This runs MCP over `stdio` so it can be launched by local agent clients.
`app.mcp` is intentionally locked to `stdio` transport only for security; no network transport is supported in this entrypoint.
In `ENV=production`, MCP startup is blocked by default. Set `MCP_ALLOW_IN_PRODUCTION=true` only for explicit, controlled use cases.

## Codex MCP config example

Use your MCP client config format with command + args + env. Example shape:

```json
{
  "mcpServers": {
    "dna": {
      "command": "uv",
      "args": ["run", "--project", "/home/admin123/Desktop/Project/dna-section-a/server", "python", "-m", "app.mcp"],
      "env": {
        "DNA_MCP_BASE_URL": "http://localhost:5173"
      }
    }
  }
}
```

If you do not rely on `~/.dna/*.credentials.json`, also include:

- `DNA_MCP_SESSION_COOKIE`
- `DNA_MCP_CSRF_TOKEN`

## Example usage

- List clients:
`clients_list`

- Create entry:
`timesheet_entry_create(work_date="2026-02-10", minutes=60, project_id=1, description="Build API")`

- Submit week:
`timesheet_week_submit(week_start="2026-02-09")`

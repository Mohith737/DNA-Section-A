from __future__ import annotations

from app.core.config import get_settings
from app.mcp.server import create_mcp_server


def main() -> None:
    settings = get_settings()
    if settings.env == "production" and not settings.mcp_allow_in_production:
        raise RuntimeError(
            "MCP server is disabled in production by default. "
            "Set MCP_ALLOW_IN_PRODUCTION=true only if you explicitly need it."
        )
    mcp_server = create_mcp_server(server_name=settings.mcp_server_name)
    # Security hardening: keep MCP local-only via stdio.
    mcp_server.run(transport="stdio")


if __name__ == "__main__":
    main()

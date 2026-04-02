from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from mimetypes import guess_type
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from starlette.middleware.sessions import SessionMiddleware

from app.api.router import root_router
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import setup_logging
from app.db.session import get_sessionmaker
from app.middleware.session_context import SessionContextMiddleware


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    get_sessionmaker()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    openapi_url = "/openapi.json" if settings.env == "development" else None
    docs_url = "/docs" if settings.env == "development" else None

    app = FastAPI(openapi_url=openapi_url, docs_url=docs_url, lifespan=lifespan)

    setup_logging()

    # Add security headers middleware
    if settings.enable_security_headers:
        from app.core.middleware import SecurityHeadersMiddleware

        app.add_middleware(SecurityHeadersMiddleware)

    app.add_middleware(SessionContextMiddleware)
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret,
        session_cookie=settings.session_cookie,
        https_only=settings.env == "production",
        same_site="lax",
    )

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    app.include_router(root_router)

    # Serve SPA assets when bundled with the API (production image)
    dist_dir: Path | None = settings.resolved_frontend_dist
    if dist_dir is not None:
        index_file = dist_dir / "index.html"
        assets_dir = dist_dir / "assets"

        if assets_dir.exists():
            from fastapi.staticfiles import StaticFiles

            app.mount(
                "/assets",
                StaticFiles(directory=assets_dir),
                name="assets",
            )

        if index_file.exists():

            @app.get("/{full_path:path}", include_in_schema=False, response_model=None)
            async def spa_catchall(full_path: str) -> Response:
                """
                Serve built SPA with client-side routing fallback.
                """

                candidate = (dist_dir / full_path).resolve()
                try:
                    candidate.relative_to(dist_dir)
                except ValueError:
                    candidate = index_file

                if candidate.is_file():
                    if candidate.suffix == ".html":
                        return HTMLResponse(candidate.read_text(encoding="utf-8"))
                    media_type = guess_type(candidate.name)[0] or "application/octet-stream"
                    return FileResponse(candidate, media_type=media_type)

                return HTMLResponse(index_file.read_text(encoding="utf-8"))

    return app


app = create_app()

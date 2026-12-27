"""FastAPI application entry point for HEALTH KAVACH AI."""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import PROJECT_ROOT, Settings, get_settings
from app.core.logging import configure_logging
from app.services.audit import AuditLogger
from app.utils.paths import resolve_project_path


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize redacted logging and emit startup/shutdown audit events."""
    configure_logging()
    audit = AuditLogger()
    audit.record(
        event_type="application_startup",
        layer="fastapi_application",
        outcome="success",
        detail="Application lifecycle initialized",
    )
    yield
    audit.record(
        event_type="application_shutdown",
        layer="fastapi_application",
        outcome="success",
    )


def _mount_frontend_spa(application: FastAPI, settings: Settings) -> None:
    """Serve built Vite SPA assets on the same origin when frontend/dist exists."""
    dist_dir = resolve_project_path(settings.frontend_dist_dir, PROJECT_ROOT)
    index_file = dist_dir / "index.html"
    if not index_file.is_file():
        return

    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        application.mount(
            "/assets",
            StaticFiles(directory=str(assets_dir)),
            name="frontend-assets",
        )

    dist_root = dist_dir.resolve()

    @application.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        if full_path == "api" or full_path.startswith("api/") or full_path.startswith("assets/"):
            raise HTTPException(status_code=404, detail="Not Found")

        if full_path:
            candidate: Path = (dist_root / full_path).resolve()
            if candidate.is_relative_to(dist_root) and candidate.is_file():
                return FileResponse(candidate)

        return FileResponse(index_file)


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        description=f"Clinical Data Intelligence Platform — {settings.app_tagline}",
        version="0.1.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    application.include_router(api_router)
    _mount_frontend_spa(application, settings)
    return application


app = create_app()

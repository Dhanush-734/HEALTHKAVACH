"""FastAPI application entry point for CLINIQ AI."""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.services.audit import AuditLogger


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize redacted logging and emit startup/shutdown audit events."""
    configure_logging()
    audit = AuditLogger()
    audit.record(
        event_type="application_startup",
        layer="fastapi_application",
        outcome="success",
        detail="Phase 0 foundation initialized",
    )
    yield
    audit.record(
        event_type="application_shutdown",
        layer="fastapi_application",
        outcome="success",
    )


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        description=f"Clinical Data Intelligence Platform — {settings.app_tagline}",
        version="0.1.0-phase0",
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
    return application


app = create_app()

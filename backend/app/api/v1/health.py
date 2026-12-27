"""Health check endpoints for Phase 0."""

from datetime import datetime, timezone
import sys
import duckdb
import fastapi
import pandas
import pydantic
from fastapi import APIRouter

from app.core.config import PROJECT_ROOT, get_settings
from app.schemas.system import DependencyVersions, HealthResponse
from app.services.database import DuckDBManager
from app.utils.paths import resolve_project_path

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Service health check")
def get_health() -> HealthResponse:
    """Return service status, Phase 0 metadata, and core runtime dependency versions."""
    settings = get_settings()
    duckdb_manager = DuckDBManager(
        resolve_project_path(settings.duckdb_path, PROJECT_ROOT)
    )
    engine_ok = duckdb_manager.verify_in_memory_engine()

    return HealthResponse(
        status="ok" if engine_ok else "degraded",
        app_name=settings.app_name,
        tagline=settings.app_tagline,
        phase=settings.app_phase,
        environment=settings.app_env,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        dependencies=DependencyVersions(
            python=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            fastapi=fastapi.__version__,
            pydantic=pydantic.__version__,
            pandas=pandas.__version__,
            duckdb=duckdb.__version__,
        ),
    )

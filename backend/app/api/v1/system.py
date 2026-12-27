"""System architecture and boundary inspection endpoints (Phase 0)."""

from fastapi import APIRouter

from app.core.config import PROJECT_ROOT, get_settings
from app.core.security import SecurityBaseline, is_path_within_directory
from app.models.dataset_contracts import REQUIRED_DATASET_FILES
from app.schemas.system import (
    ArchitectureLayerInfo,
    SecurityControlsStatus,
    StorageBoundariesInfo,
    SystemArchitectureResponse,
)
from app.utils.paths import resolve_project_path

router = APIRouter(prefix="/system", tags=["System"])


@router.get(
    "/architecture",
    response_model=SystemArchitectureResponse,
    summary="Inspect HEALTH KAVACH AI 8-layer architecture",
)
def get_system_architecture() -> SystemArchitectureResponse:
    """Return the 8-layer architecture contract and Phase 0 security boundaries."""
    settings = get_settings()
    baseline = SecurityBaseline(min_cohort_threshold=settings.min_cohort_threshold)

    raw_path = resolve_project_path(settings.raw_data_dir, PROJECT_ROOT)
    raw_external = not is_path_within_directory(raw_path, PROJECT_ROOT)

    layers = [
        ArchitectureLayerInfo(
            layer_number=1,
            name="Frontend Presentation Layer",
            responsibility="Enterprise healthcare SaaS UI, routing, and design system.",
            module_path="frontend/src/",
            phase0_status="initialized",
        ),
        ArchitectureLayerInfo(
            layer_number=2,
            name="FastAPI Application Layer",
            responsibility="HTTP endpoints, Pydantic contracts, CORS, and lifecycle.",
            module_path="backend/app/api/ & backend/app/main.py",
            phase0_status="initialized",
        ),
        ArchitectureLayerInfo(
            layer_number=3,
            name="Data Ingestion Layer",
            responsibility="Dataset directory validation and Phase 1+ row rejection tracking.",
            module_path="backend/app/services/ingestion/",
            phase0_status="initialized",
        ),
        ArchitectureLayerInfo(
            layer_number=4,
            name="Data Normalization Layer",
            responsibility="Standardized dates, units, drug naming, and deduplication (Phase 1+).",
            module_path="backend/app/services/normalization/",
            phase0_status="interface_ready",
        ),
        ArchitectureLayerInfo(
            layer_number=5,
            name="Privacy & Security Layer",
            responsibility="Pseudonymization, date shifting, and cohort count thresholds (Phase 1+).",
            module_path="backend/app/services/privacy/ & backend/app/core/security.py",
            phase0_status="interface_ready",
        ),
        ArchitectureLayerInfo(
            layer_number=6,
            name="Clinical Analytics Layer",
            responsibility="Cohort analytics and research query execution (Phase 1+).",
            module_path="backend/app/services/analytics/",
            phase0_status="interface_ready",
        ),
        ArchitectureLayerInfo(
            layer_number=7,
            name="DuckDB Database Layer",
            responsibility="Analytical relational storage and connection lifecycle.",
            module_path="backend/app/services/database/ & backend/app/models/",
            phase0_status="initialized",
        ),
        ArchitectureLayerInfo(
            layer_number=8,
            name="Audit & Monitoring Layer",
            responsibility="Redacted structured logging and operational audit events.",
            module_path="backend/app/services/audit/ & backend/app/core/logging.py",
            phase0_status="initialized",
        ),
    ]

    return SystemArchitectureResponse(
        app_name=settings.app_name,
        tagline=settings.app_tagline,
        phase=settings.app_phase,
        layers=layers,
        required_dataset_files=list(REQUIRED_DATASET_FILES),
        storage_boundaries=StorageBoundariesInfo(
            raw_data_configured=bool(settings.raw_data_dir.strip()),
            processed_dir_configured=bool(settings.processed_data_dir.strip()),
            duckdb_path_configured=bool(settings.duckdb_path.strip()),
            reports_dir_configured=bool(settings.reports_dir.strip()),
            raw_data_external_to_repo=raw_external,
        ),
        security_controls=SecurityControlsStatus(
            env_gitignored=baseline.env_gitignored,
            dataset_external_to_git=raw_external,
            pii_logging_redaction_filter=baseline.pii_logging_redaction_filter,
            min_cohort_threshold=baseline.min_cohort_threshold,
            ingestion_active=baseline.ingestion_active,
            pseudonymization_active=baseline.pseudonymization_active,
            compliance_notice=(
                "Phase 0 foundational controls only; ingestion, pseudonymization, and "
                "privacy verification are scheduled for subsequent phases."
            ),
        ),
        phase_notes={
            "current_phase": "Phase 0 — Enterprise Project Foundation & Architecture",
            "data_policy": "No clinical data loaded, stored, or queried in Phase 0.",
        },
    )

"""FastAPI endpoints for Phase 2 normalization status, report, and quality intelligence."""

from fastapi import APIRouter, HTTPException

from app.core.config import PROJECT_ROOT, get_settings
from app.schemas.normalization import (
    NormalizationQualityResponse,
    NormalizationReportResponse,
    NormalizationStatusResponse,
)
from app.services.database import DuckDBManager
from app.services.normalization import (
    load_normalization_report,
    load_normalization_status,
)
from app.utils.paths import resolve_project_path

router = APIRouter(prefix="/normalization", tags=["Normalization"])


@router.get(
    "/status",
    response_model=NormalizationStatusResponse,
    summary="Get current or latest normalization monitor status",
)
def get_normalization_status() -> NormalizationStatusResponse:
    """Return non-PII normalization execution progress and completion status."""
    settings = get_settings()
    reports_dir = resolve_project_path(settings.reports_dir, PROJECT_ROOT)
    state = load_normalization_status(reports_dir / "normalization_status.json")
    return NormalizationStatusResponse(**state.to_dict())


@router.get(
    "/report",
    response_model=NormalizationReportResponse,
    summary="Get latest Phase 2 normalization audit report",
)
def get_normalization_report() -> NormalizationReportResponse:
    """Return the latest persisted non-PII normalization report."""
    settings = get_settings()
    reports_dir = resolve_project_path(settings.reports_dir, PROJECT_ROOT)
    report = load_normalization_report(reports_dir / "normalization_report.json")
    if report is None:
        raise HTTPException(
            status_code=404,
            detail="No normalization report found. Run normalization first.",
        )
    return NormalizationReportResponse(**report)


@router.get(
    "/quality",
    response_model=NormalizationQualityResponse,
    summary="Get Phase 2 data quality intelligence metrics and formulas",
)
def get_normalization_quality() -> NormalizationQualityResponse:
    """Return aggregate quality metrics, documented formulas, and DuckDB norm_* counts."""
    settings = get_settings()
    reports_dir = resolve_project_path(settings.reports_dir, PROJECT_ROOT)
    duckdb_path = resolve_project_path(settings.duckdb_path, PROJECT_ROOT)

    report = load_normalization_report(reports_dir / "normalization_report.json")
    if report is None:
        raise HTTPException(
            status_code=404,
            detail="No normalization report found. Run normalization first.",
        )

    quality = report.get("quality_summary", {})
    norm_counts = DuckDBManager(duckdb_path).get_normalized_table_counts()
    return NormalizationQualityResponse(
        run_id=report["run_id"],
        overall_completeness=quality.get("overall_completeness", 0.0),
        overall_validity=quality.get("overall_validity", 0.0),
        overall_consistency=quality.get("overall_consistency", 0.0),
        terminology_resolution_rate=quality.get("terminology_resolution_rate", 0.0),
        tables=quality.get("tables", []),
        formulas=quality.get("formulas", {}),
        duckdb_normalized_counts=norm_counts,
    )

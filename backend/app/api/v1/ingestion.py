"""FastAPI endpoints for Phase 1 ingestion monitoring and reporting."""

from fastapi import APIRouter, HTTPException

from app.core.config import PROJECT_ROOT, get_settings
from app.schemas.ingestion import (
    FileIngestionSummary,
    IngestionFilesResponse,
    IngestionReportResponse,
    IngestionStatusResponse,
)
from app.services.database import DuckDBManager
from app.services.ingestion import IngestionMonitor, load_ingestion_report
from app.utils.paths import resolve_project_path

router = APIRouter(prefix="/ingestion", tags=["Ingestion"])


@router.get(
    "/status",
    response_model=IngestionStatusResponse,
    summary="Get current or latest ingestion monitor status",
)
def get_ingestion_status() -> IngestionStatusResponse:
    """Return non-PII ingestion monitor progress and completion state."""
    settings = get_settings()
    reports_dir = resolve_project_path(settings.reports_dir, PROJECT_ROOT)
    state = IngestionMonitor.load_latest(reports_dir / "ingestion_status.json")
    return IngestionStatusResponse(**state.to_dict())


@router.get(
    "/report",
    response_model=IngestionReportResponse,
    summary="Get latest Phase 1 ingestion report",
)
def get_ingestion_report() -> IngestionReportResponse:
    """Return the latest persisted non-PII ingestion report."""
    settings = get_settings()
    reports_dir = resolve_project_path(settings.reports_dir, PROJECT_ROOT)
    report = load_ingestion_report(reports_dir / "ingestion_report.json")
    if report is None:
        raise HTTPException(
            status_code=404,
            detail="No ingestion report found. Run ingestion via run.py first.",
        )
    return IngestionReportResponse(**report)


@router.get(
    "/files",
    response_model=IngestionFilesResponse,
    summary="Get per-file ingestion metrics and DuckDB accepted counts",
)
def get_ingestion_files() -> IngestionFilesResponse:
    """Return per-file accounting from the latest report and DuckDB accepted table counts."""
    settings = get_settings()
    reports_dir = resolve_project_path(settings.reports_dir, PROJECT_ROOT)
    duckdb_path = resolve_project_path(settings.duckdb_path, PROJECT_ROOT)

    report = load_ingestion_report(reports_dir / "ingestion_report.json")
    duckdb_counts = DuckDBManager(duckdb_path).get_accepted_table_counts()

    if report is None:
        return IngestionFilesResponse(
            run_id=None,
            report_available=False,
            files=[],
            duckdb_accepted_counts=duckdb_counts,
        )

    files = [FileIngestionSummary(**item) for item in report.get("files", [])]
    return IngestionFilesResponse(
        run_id=report.get("run_id"),
        report_available=True,
        files=files,
        duckdb_accepted_counts=duckdb_counts,
    )

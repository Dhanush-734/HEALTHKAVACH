"""FastAPI endpoints for Phase 3 privacy status and audit report (no patient records)."""

from fastapi import APIRouter, HTTPException

from app.core.config import PROJECT_ROOT, get_settings
from app.schemas.privacy import PrivacyReportResponse, PrivacyStatusResponse
from app.services.privacy import load_privacy_report, load_privacy_status
from app.utils.paths import resolve_project_path

router = APIRouter(prefix="/privacy", tags=["Privacy"])


@router.get(
    "/status",
    response_model=PrivacyStatusResponse,
    summary="Get current or latest privacy transformation status",
)
def get_privacy_status() -> PrivacyStatusResponse:
    """Return non-PII privacy transformation progress and leak-scan status."""
    settings = get_settings()
    reports_dir = resolve_project_path(settings.reports_dir, PROJECT_ROOT)
    state = load_privacy_status(reports_dir / "privacy_status.json")
    return PrivacyStatusResponse(**state.to_dict())


@router.get(
    "/report",
    response_model=PrivacyReportResponse,
    summary="Get latest Phase 3 privacy audit report",
)
def get_privacy_report() -> PrivacyReportResponse:
    """Return non-PII privacy transformation metrics and leak scan summary."""
    settings = get_settings()
    reports_dir = resolve_project_path(settings.reports_dir, PROJECT_ROOT)
    report = load_privacy_report(reports_dir / "privacy_report.json")
    if report is None:
        raise HTTPException(
            status_code=404,
            detail="No privacy report found. Run Privacy Shield first.",
        )
    return PrivacyReportResponse(**report)

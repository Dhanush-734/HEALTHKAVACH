"""Pydantic schemas for Phase 3 privacy status and audit report APIs (no patient data)."""

from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel


class PrivacyStatusResponse(BaseModel):
    """Non-PII privacy transformation execution status."""

    run_id: Optional[str] = None
    current_stage: str
    status: Literal["idle", "running", "completed", "failed"]
    pseudonymized_patients: int
    leak_scan_passed: Optional[bool] = None
    duration_seconds: float
    error_message: Optional[str] = None


class PrivacyReportResponse(BaseModel):
    """Non-PII Phase 3 privacy audit report."""

    run_id: str
    started_at_utc: str
    finished_at_utc: str
    duration_seconds: float
    status: Literal["completed", "failed"]
    privacy_transformation_version: str
    pseudonymized_patients: int
    identifiers_replaced_by_category: Dict[str, int]
    personal_fields_removed_count: int
    birth_dates_removed_count: int
    ages_calculated_count: int
    ages_capped_at_90_count: int
    dates_shifted_count: int
    table_counts: Dict[str, int]
    leak_scan: Dict[str, Any]
    validation_checks: Dict[str, Any]
    error_message: Optional[str] = None

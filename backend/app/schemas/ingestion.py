"""Pydantic schemas for Phase 1 ingestion status, report, and file accounting APIs."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel


class IngestionStatusResponse(BaseModel):
    """Live or persisted ingestion monitor status (non-PII)."""

    run_id: Optional[str] = None
    current_stage: str
    current_file: Optional[str] = None
    total_rows_processed: int
    accepted_rows: int
    rejected_rows: int
    progress_percentage: float
    duration_seconds: float
    status: Literal["idle", "running", "completed", "failed"]
    error_message: Optional[str] = None


class FileIngestionSummary(BaseModel):
    """Per-file row accounting and rejection breakdown."""

    source_file: str
    status: Literal["completed", "failed"]
    total_input_rows: int
    accepted_rows: int
    rejected_rows: int
    missing_required_field_count: int
    invalid_date_count: int
    unknown_patient_count: int
    malformed_row_count: int


class IngestionReportResponse(BaseModel):
    """Full Phase 1 ingestion report response."""

    run_id: str
    started_at_utc: str
    finished_at_utc: str
    duration_seconds: float
    status: Literal["completed", "failed"]
    source_files: List[str]
    files: List[FileIngestionSummary]
    totals: Dict[str, int]
    rejection_categories: Dict[str, int]
    validation_summary: Dict[str, Any]
    error_message: Optional[str] = None


class IngestionFilesResponse(BaseModel):
    """Summary of source file ingestion accounting and DuckDB accepted table counts."""

    run_id: Optional[str] = None
    report_available: bool
    files: List[FileIngestionSummary]
    duckdb_accepted_counts: Dict[str, int]

"""Pydantic schemas for Phase 2 normalization status, report, and quality APIs."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel


class NormalizationStatusResponse(BaseModel):
    """Live or persisted normalization execution state (non-PII)."""

    run_id: Optional[str] = None
    current_stage: str
    current_table: Optional[str] = None
    total_rows_processed: int
    retained_rows: int
    duplicates_removed: int
    invalid_rejected: int
    progress_percentage: float
    duration_seconds: float
    status: Literal["idle", "running", "completed", "failed"]
    error_message: Optional[str] = None


class TableNormalizationSummary(BaseModel):
    """Per-table Phase 2 normalization accounting."""

    source_file: str
    table_name: str
    input_accepted_rows: int
    normalized_retained_rows: int
    duplicate_rows_removed: int
    invalid_rows_rejected: int
    dates_normalized_count: int
    invalid_dates_rejected: int
    unit_conversions_count: int
    unknown_units_rejected: int
    medications_mapped_rxnorm: int
    medications_mapped_parsed: int
    medications_unresolved: int
    combination_medications_count: int


class NormalizationReportResponse(BaseModel):
    """Full Phase 2 normalization audit report."""

    run_id: str
    started_at_utc: str
    finished_at_utc: str
    duration_seconds: float
    status: Literal["completed", "failed"]
    source_dataset: str
    rule_versions: Dict[str, str]
    files: List[TableNormalizationSummary]
    totals: Dict[str, int]
    missing_value_statistics: Dict[str, Dict[str, int]]
    quality_summary: Dict[str, Any]
    error_message: Optional[str] = None


class NormalizationQualityResponse(BaseModel):
    """Quality intelligence metrics and documented formulas."""

    run_id: str
    overall_completeness: float
    overall_validity: float
    overall_consistency: float
    terminology_resolution_rate: float
    tables: List[Dict[str, Any]]
    formulas: Dict[str, str]
    duckdb_normalized_counts: Dict[str, int]

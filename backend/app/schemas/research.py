"""Pydantic response schemas for Phase 4 privacy-safe clinical research APIs."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class ProtectedCountSchema(BaseModel):
    """Privacy-guarded aggregate count."""

    count: Optional[int] = None
    suppressed: bool
    suppression_reason: Optional[str] = None
    minimum_threshold: int


class ResearchStatusResponse(BaseModel):
    """Readiness and configuration status of the Phase 4 research engine."""

    status: str
    secure_tables_ready: bool
    secure_table_counts: Dict[str, int]
    minimum_cohort_threshold: int
    latest_report_available: bool
    latest_run_id: Optional[str] = None


class ChallengeResultResponse(BaseModel):
    """Hackathon challenge result with safe stage metrics and methodology."""

    run_id: str
    executed_at_utc: str
    duration_seconds: float
    research_question: str
    query_version: str
    challenge_result: Dict[str, Any]
    stage_metrics: Dict[str, ProtectedCountSchema]
    exclusion_metrics: Dict[str, ProtectedCountSchema]
    suppression_decisions: List[str]
    explanation: Dict[str, Any]
    known_limitations: List[str]


class ResearchExplanationResponse(BaseModel):
    """Methodological explanation of the challenge query."""

    research_question: str
    query_version: str
    rules: Dict[str, str]
    data_sources: List[str]


class AggregateQueryResponse(BaseModel):
    """Privacy-safe aggregate patient count response."""

    query_type: str
    criteria: Dict[str, Any]
    patient_count: Optional[int] = None
    suppressed: bool
    suppression_reason: Optional[str] = None
    disclosure_decision: str
    minimum_threshold: int


class SafeLedgerEntrySchema(BaseModel):
    """Non-PII query ledger entry."""

    timestamp_utc: str
    query_type: str
    base_target: str
    query_fingerprint: str
    refinement_keys: List[str]
    decision: str
    suppressed: bool


class ResearchLedgerResponse(BaseModel):
    """Safe query ledger activity summary."""

    available: bool
    minimum_cohort_threshold: int
    total_entries: int
    permitted_count: int
    suppressed_count: int
    limitations: str
    recent_entries: List[SafeLedgerEntrySchema]


class FilterOptionSchema(BaseModel):
    """Allowlisted clinical filter option with >= min_threshold patients."""

    value: str
    label: str
    extra: Optional[str] = None


class ResearchFiltersResponse(BaseModel):
    """Supported filter options loaded dynamically from secure_* tables."""

    diagnoses: List[FilterOptionSchema]
    medications: List[FilterOptionSchema]
    labs: List[FilterOptionSchema]

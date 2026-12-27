"""Pydantic response schemas for Phase 0 system health and architecture APIs."""

from typing import Dict, List, Literal
from pydantic import BaseModel, Field


class DependencyVersions(BaseModel):
    """Installed core runtime dependency versions."""

    python: str
    fastapi: str
    pydantic: str
    pandas: str
    duckdb: str


class HealthResponse(BaseModel):
    """System health check payload."""

    status: Literal["ok", "degraded"]
    app_name: str
    tagline: str
    phase: int
    environment: str
    timestamp_utc: str
    dependencies: DependencyVersions


class ArchitectureLayerInfo(BaseModel):
    """Metadata describing one layer in the 8-layer CLINIQ AI architecture."""

    layer_number: int = Field(ge=1, le=8)
    name: str
    responsibility: str
    module_path: str
    phase0_status: Literal["initialized", "interface_ready"]


class StorageBoundariesInfo(BaseModel):
    """Configured storage separation status without exposing sensitive host details."""

    raw_data_configured: bool
    processed_dir_configured: bool
    duckdb_path_configured: bool
    reports_dir_configured: bool
    raw_data_external_to_repo: bool


class SecurityControlsStatus(BaseModel):
    """Phase 0 foundational security status."""

    env_gitignored: bool
    dataset_external_to_git: bool
    pii_logging_redaction_filter: bool
    min_cohort_threshold: int
    ingestion_active: bool
    pseudonymization_active: bool
    compliance_notice: str


class SystemArchitectureResponse(BaseModel):
    """Full architectural blueprint and Phase 0 readiness summary."""

    app_name: str
    tagline: str
    phase: int
    layers: List[ArchitectureLayerInfo]
    required_dataset_files: List[str]
    storage_boundaries: StorageBoundariesInfo
    security_controls: SecurityControlsStatus
    phase_notes: Dict[str, str]

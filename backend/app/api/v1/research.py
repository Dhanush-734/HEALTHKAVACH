"""FastAPI endpoints for Phase 4 Clinical Research Engine & Privacy-Safe Aggregate Queries."""

import json
from typing import Optional, Set
from fastapi import APIRouter, HTTPException, Query, Request

from app.core.config import PROJECT_ROOT, get_settings
from app.schemas.research import (
    AggregateQueryResponse,
    ChallengeResultResponse,
    FilterOptionSchema,
    ResearchExplanationResponse,
    ResearchFiltersResponse,
    ResearchLedgerResponse,
    ResearchStatusResponse,
    SafeLedgerEntrySchema,
)
from app.services.database import DuckDBManager
from app.services.research import (
    AggregateQueryEngine,
    ClinicalResearchService,
    build_challenge_explanation,
    load_research_report,
)
from app.utils.paths import resolve_project_path

router = APIRouter(prefix="/research", tags=["Research"])


def _reject_unexpected_params(request: Request, allowed: Set[str]) -> None:
    unexpected = set(request.query_params.keys()) - allowed
    if unexpected:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported query parameter(s): {', '.join(sorted(unexpected))}.",
        )


@router.get(
    "/status",
    response_model=ResearchStatusResponse,
    summary="Get Phase 4 research engine readiness and secure table status",
)
def get_research_status() -> ResearchStatusResponse:
    """Return readiness of secure_* tables and latest research report metadata."""
    settings = get_settings()
    duckdb_path = resolve_project_path(settings.duckdb_path, PROJECT_ROOT)
    reports_dir = resolve_project_path(settings.reports_dir, PROJECT_ROOT)

    counts = DuckDBManager(duckdb_path).get_secure_table_counts()
    ready = all(counts.get(t, 0) > 0 for t in ("patients", "conditions", "medications", "observations"))
    report = load_research_report(reports_dir / "research_report.json")

    return ResearchStatusResponse(
        status="ready" if ready else "awaiting_privacy_shield",
        secure_tables_ready=ready,
        secure_table_counts=counts,
        minimum_cohort_threshold=settings.min_cohort_threshold,
        latest_report_available=report is not None,
        latest_run_id=report.get("run_id") if report else None,
    )


@router.get(
    "/challenge-result",
    response_model=ChallengeResultResponse,
    summary="Execute and return the Hackathon research challenge result",
)
def get_challenge_result() -> ChallengeResultResponse:
    """Execute the challenge query on secure_* DuckDB tables with disclosure controls."""
    settings = get_settings()
    duckdb_path = resolve_project_path(settings.duckdb_path, PROJECT_ROOT)
    reports_dir = resolve_project_path(settings.reports_dir, PROJECT_ROOT)

    counts = DuckDBManager(duckdb_path).get_secure_table_counts()
    if counts.get("patients", 0) == 0:
        raise HTTPException(
            status_code=409,
            detail="Privacy-protected secure_* tables are empty. Run Phase 3 Privacy Shield first.",
        )

    service = ClinicalResearchService(
        duckdb_path=duckdb_path,
        reports_dir=reports_dir,
        min_cohort_threshold=settings.min_cohort_threshold,
    )
    report = service.run_challenge_query()
    explanation = build_challenge_explanation(settings.min_cohort_threshold)

    return ChallengeResultResponse(
        run_id=report.run_id,
        executed_at_utc=report.executed_at_utc,
        duration_seconds=round(report.duration_seconds, 3),
        research_question=report.research_question,
        query_version=report.query_version,
        challenge_result=report.challenge_result,
        stage_metrics=report.stage_metrics,
        exclusion_metrics=report.exclusion_metrics,
        suppression_decisions=report.suppression_decisions,
        explanation=explanation,
        known_limitations=report.known_limitations,
    )


@router.get(
    "/explanation",
    response_model=ResearchExplanationResponse,
    summary="Get methodological explanation for the research challenge",
)
def get_research_explanation() -> ResearchExplanationResponse:
    """Return human-readable clinical inclusion and privacy rules."""
    settings = get_settings()
    return ResearchExplanationResponse(
        **build_challenge_explanation(settings.min_cohort_threshold)
    )


@router.get(
    "/aggregate/diagnosis",
    response_model=AggregateQueryResponse,
    summary="Aggregate patient count by SNOMED diagnosis code",
)
def aggregate_by_diagnosis(
    request: Request,
    code: str = Query(..., min_length=1, max_length=32, description="SNOMED diagnosis code"),
    gender: Optional[str] = Query(default=None, max_length=8, description="Optional gender filter (M/F)"),
    state: Optional[str] = Query(default=None, max_length=40, description="Optional state filter"),
) -> AggregateQueryResponse:
    """Count distinct secure patients matching an allowlisted diagnosis code."""
    _reject_unexpected_params(request, {"code", "gender", "state"})
    settings = get_settings()
    engine = AggregateQueryEngine(
        duckdb_path=resolve_project_path(settings.duckdb_path, PROJECT_ROOT),
        ledger_path=resolve_project_path(settings.reports_dir, PROJECT_ROOT) / "query_ledger.json",
        min_threshold=settings.min_cohort_threshold,
    )
    try:
        res = engine.count_by_diagnosis(code=code, gender=gender, state=state)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return AggregateQueryResponse(**res.__dict__)


@router.get(
    "/aggregate/medication",
    response_model=AggregateQueryResponse,
    summary="Aggregate patient count by normalized generic medication name",
)
def aggregate_by_medication(
    request: Request,
    generic_name: str = Query(..., min_length=1, max_length=80, description="Normalized generic medication name"),
    gender: Optional[str] = Query(default=None, max_length=8, description="Optional gender filter (M/F)"),
    state: Optional[str] = Query(default=None, max_length=40, description="Optional state filter"),
) -> AggregateQueryResponse:
    """Count distinct secure patients with a verified medication active ingredient."""
    _reject_unexpected_params(request, {"generic_name", "gender", "state"})
    settings = get_settings()
    engine = AggregateQueryEngine(
        duckdb_path=resolve_project_path(settings.duckdb_path, PROJECT_ROOT),
        ledger_path=resolve_project_path(settings.reports_dir, PROJECT_ROOT) / "query_ledger.json",
        min_threshold=settings.min_cohort_threshold,
    )
    try:
        res = engine.count_by_medication(generic_name=generic_name, gender=gender, state=state)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return AggregateQueryResponse(**res.__dict__)


@router.get(
    "/aggregate/lab",
    response_model=AggregateQueryResponse,
    summary="Aggregate patient count by LOINC lab code and optional threshold",
)
def aggregate_by_lab(
    request: Request,
    loinc_code: str = Query(..., min_length=1, max_length=32, description="LOINC observation code"),
    operator: Optional[str] = Query(default=None, max_length=8, description="Comparison operator: gt, gte, lt, lte, eq"),
    value: Optional[float] = Query(default=None, description="Numeric threshold in canonical units"),
    gender: Optional[str] = Query(default=None, max_length=8, description="Optional gender filter (M/F)"),
    state: Optional[str] = Query(default=None, max_length=40, description="Optional state filter"),
) -> AggregateQueryResponse:
    """Count distinct secure patients matching a LOINC code and optional threshold."""
    _reject_unexpected_params(request, {"loinc_code", "operator", "value", "gender", "state"})
    settings = get_settings()
    engine = AggregateQueryEngine(
        duckdb_path=resolve_project_path(settings.duckdb_path, PROJECT_ROOT),
        ledger_path=resolve_project_path(settings.reports_dir, PROJECT_ROOT) / "query_ledger.json",
        min_threshold=settings.min_cohort_threshold,
    )
    try:
        res = engine.count_by_lab(
            loinc_code=loinc_code,
            operator=operator,
            value=value,
            gender=gender,
            state=state,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return AggregateQueryResponse(**res.__dict__)


@router.get(
    "/ledger",
    response_model=ResearchLedgerResponse,
    summary="Get safe query ledger metadata and disclosure decisions",
)
def get_research_ledger() -> ResearchLedgerResponse:
    """Return non-PII query ledger activity without counts or patient identifiers."""
    settings = get_settings()
    ledger_path = resolve_project_path(settings.reports_dir, PROJECT_ROOT) / "query_ledger.json"
    if not ledger_path.exists() or not ledger_path.is_file():
        return ResearchLedgerResponse(
            available=False,
            minimum_cohort_threshold=settings.min_cohort_threshold,
            total_entries=0,
            permitted_count=0,
            suppressed_count=0,
            limitations="Query ledger not yet initialized.",
            recent_entries=[],
        )

    payload = json.loads(ledger_path.read_text(encoding="utf-8"))
    entries = payload.get("entries", [])
    recent = [
        SafeLedgerEntrySchema(
            timestamp_utc=e["timestamp_utc"],
            query_type=e["query_type"],
            base_target=e["base_target"],
            query_fingerprint=e["query_fingerprint"],
            refinement_keys=e.get("refinement_keys", []),
            decision=e["decision"],
            suppressed=bool(e["suppressed"]),
        )
        for e in reversed(entries[-25:])
    ]
    return ResearchLedgerResponse(
        available=True,
        minimum_cohort_threshold=int(payload.get("minimum_cohort_threshold", settings.min_cohort_threshold)),
        total_entries=len(entries),
        permitted_count=sum(1 for e in entries if not e.get("suppressed")),
        suppressed_count=sum(1 for e in entries if e.get("suppressed")),
        limitations=payload.get("limitations", ""),
        recent_entries=recent,
    )


@router.get(
    "/filters",
    response_model=ResearchFiltersResponse,
    summary="Get allowlisted clinical filter options with >= minimum threshold patients",
)
def get_research_filters() -> ResearchFiltersResponse:
    """Return top safe clinical codes from secure_* tables (only cohorts >= min_threshold)."""
    settings = get_settings()
    threshold = settings.min_cohort_threshold
    duckdb_path = resolve_project_path(settings.duckdb_path, PROJECT_ROOT)
    db = DuckDBManager(duckdb_path)
    counts = db.get_secure_table_counts()
    if counts.get("patients", 0) == 0:
        return ResearchFiltersResponse(diagnoses=[], medications=[], labs=[])

    with db.thread_lock():
        conn = db.connect_read_only()
        try:
            diag_rows = conn.execute(
                """
                SELECT CODE, ANY_VALUE(DESCRIPTION) AS desc
                FROM secure_conditions
                GROUP BY CODE
                HAVING COUNT(DISTINCT patient_id) >= ?
                ORDER BY COUNT(DISTINCT patient_id) DESC
                LIMIT 15
                """,
                [threshold],
            ).fetchall()

            med_rows = conn.execute(
                """
                SELECT normalized_generic_name
                FROM secure_medications
                WHERE medication_mapping_status IN ('mapped_rxnorm', 'mapped_parsed')
                  AND normalized_generic_name IS NOT NULL
                GROUP BY normalized_generic_name
                HAVING COUNT(DISTINCT patient_id) >= ?
                ORDER BY COUNT(DISTINCT patient_id) DESC
                LIMIT 15
                """,
                [threshold],
            ).fetchall()

            lab_rows = conn.execute(
                """
                SELECT CODE, ANY_VALUE(DESCRIPTION) AS desc, ANY_VALUE(canonical_unit) AS unit
                FROM secure_observations
                WHERE normalized_numeric_value IS NOT NULL
                  AND canonical_unit IS NOT NULL
                GROUP BY CODE
                HAVING COUNT(DISTINCT patient_id) >= ?
                ORDER BY COUNT(DISTINCT patient_id) DESC
                LIMIT 15
                """,
                [threshold],
            ).fetchall()
        finally:
            conn.close()

    return ResearchFiltersResponse(
        diagnoses=[FilterOptionSchema(value=str(c), label=f"{d} ({c})") for c, d in diag_rows],
        medications=[FilterOptionSchema(value=str(m), label=str(m).title()) for (m,) in med_rows],
        labs=[FilterOptionSchema(value=str(c), label=f"{d} ({c})", extra=str(u)) for c, d, u in lab_rows],
    )

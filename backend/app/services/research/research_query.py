"""Core Phase 4 clinical research challenge orchestrator."""

from datetime import datetime, timezone
from pathlib import Path
import time
from uuid import uuid4

from app.services.audit import AuditLogger
from app.services.database import DuckDBManager
from app.services.research.cohort_builder import compute_challenge_cohort_counts
from app.services.research.disclosure_guard import DisclosureGuard
from app.services.research.explanation_service import (
    RESEARCH_QUERY_VERSION,
    RESEARCH_QUESTION,
    build_challenge_explanation,
)
from app.services.research.query_ledger import DIFFERENCING_LIMITATIONS, QueryLedger
from app.services.research.research_report import (
    ResearchReportData,
    write_research_report,
)


class ClinicalResearchService:
    """Executes the Hackathon challenge query on secure_* DuckDB tables with disclosure controls."""

    def __init__(
        self,
        duckdb_path: Path,
        reports_dir: Path,
        min_cohort_threshold: int = 10,
    ) -> None:
        self.duckdb_manager = DuckDBManager(duckdb_path)
        self.reports_dir = reports_dir
        self.min_cohort_threshold = min_cohort_threshold
        self.guard = DisclosureGuard(min_threshold=min_cohort_threshold)
        self.ledger = QueryLedger(
            ledger_path=reports_dir / "query_ledger.json",
            min_threshold=min_cohort_threshold,
        )
        self.audit = AuditLogger()

    def run_challenge_query(self) -> ResearchReportData:
        """Compute the challenge result, guard all counts, record ledger, and write report."""
        run_id = f"res_{uuid4().hex[:12]}"
        executed_iso = datetime.now(timezone.utc).isoformat()
        start_perf = time.perf_counter()

        self.audit.record(
            event_type="research_challenge_started",
            layer="clinical_analytics",
            outcome="started",
            detail=f"run_id={run_id}",
        )

        with self.duckdb_manager.thread_lock():
            conn = self.duckdb_manager.connect_read_only()
            try:
                raw_counts = compute_challenge_cohort_counts(conn)
            finally:
                conn.close()

        # Apply DisclosureGuard to the final answer and every stage/exclusion metric
        final_protected, final_decision = self.ledger.evaluate_and_record(
            query_type="challenge_result",
            base_target="t2d_metformin_hba1c_gt_5_7",
            params={"version": RESEARCH_QUERY_VERSION},
            refinement_keys=[],
            raw_count=raw_counts.final_qualifying_patients,
        )

        stage_metrics = {
            "total_secure_patients": self.guard.protect_count(raw_counts.total_secure_patients).to_dict(),
            "t2d_diagnosed_patients": self.guard.protect_count(raw_counts.t2d_diagnosed_patients).to_dict(),
            "verified_metformin_patients": self.guard.protect_count(raw_counts.verified_metformin_patients).to_dict(),
            "t2d_and_metformin_patients": self.guard.protect_count(raw_counts.t2d_and_metformin_patients).to_dict(),
            "age_18_plus_eligible_patients": self.guard.protect_count(raw_counts.age_18_plus_eligible_patients).to_dict(),
            "final_qualifying_patients": final_protected.to_dict(),
        }

        exclusion_metrics = {
            "excluded_under_18": self.guard.protect_count(raw_counts.excluded_under_18).to_dict(),
            "excluded_missing_age_or_metformin": self.guard.protect_count(
                raw_counts.excluded_missing_age_or_metformin
            ).to_dict(),
        }

        suppression_decisions = []
        for name, item in {**stage_metrics, **exclusion_metrics}.items():
            if item["suppressed"]:
                suppression_decisions.append(f"{name}: suppressed (< {self.min_cohort_threshold})")

        explanation = build_challenge_explanation(self.min_cohort_threshold)
        duration = time.perf_counter() - start_perf

        report = ResearchReportData(
            run_id=run_id,
            executed_at_utc=executed_iso,
            duration_seconds=duration,
            status="completed",
            research_question=RESEARCH_QUESTION,
            query_version=RESEARCH_QUERY_VERSION,
            data_sources=explanation["data_sources"],
            rule_definitions=explanation["rules"],
            challenge_result={
                **final_protected.to_dict(),
                "disclosure_decision": final_decision,
            },
            stage_metrics=stage_metrics,
            exclusion_metrics=exclusion_metrics,
            suppression_decisions=suppression_decisions,
            validation_status={
                "source_tables_verified": True,
                "disclosure_guard_applied": True,
                "minimum_cohort_threshold": self.min_cohort_threshold,
            },
            known_limitations=[
                DIFFERENCING_LIMITATIONS,
                "Unresolved medication mappings from Phase 2 are excluded rather than guessed as metformin.",
                "Patients aged > 90 are capped at 90 in secure_patients; this preserves >= 18 eligibility.",
            ],
        )

        write_research_report(report, self.reports_dir / "research_report.json")
        self.audit.record(
            event_type="research_challenge_completed",
            layer="clinical_analytics",
            outcome="success",
            detail=f"run_id={run_id} decision={final_decision}",
        )
        return report

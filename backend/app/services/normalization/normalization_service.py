"""Core Phase 2 Clinical Data Normalization & Quality Intelligence orchestrator."""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import time
from typing import Any, Dict, List, Literal, Optional, Tuple
from uuid import uuid4

from app.models.dataset_contracts import DATASET_CONTRACTS
from app.services.audit import AuditLogger
from app.services.database import DuckDBManager
from app.services.normalization.date_normalizer import (
    DATE_NORMALIZATION_VERSION,
    normalize_date_to_yyyy_mm_dd,
)
from app.services.normalization.duplicate_detector import (
    DUPLICATE_DETECTION_VERSION,
    ExactDuplicateDetector,
)
from app.services.normalization.lab_unit_normalizer import (
    UNIT_MAPPING_VERSION,
    normalize_observation_unit,
)
from app.services.normalization.medication_normalizer import (
    MEDICATION_MAPPING_VERSION,
    normalize_medication,
)
from app.services.normalization.missing_value_handler import (
    MISSING_VALUE_POLICY_VERSION,
    MissingValueTracker,
    interpret_death_date,
    interpret_observation_unit,
    interpret_stop_date,
)
from app.services.normalization.normalization_report import (
    NormalizationAuditWriter,
    NormalizationReportData,
    TableNormalizationMetrics,
    write_normalization_report,
)
from app.services.normalization.quality_analyzer import compute_quality_summary

logger = logging.getLogger("cliniq.normalization")

PROVENANCE_COLS = (
    "_ingestion_run_id",
    "_source_file",
    "_source_line_number",
    "_ingested_at_utc",
)
NORM_META_COLS = ("_normalization_run_id", "_normalized_at_utc")

RAW_PATIENTS_COLS = DATASET_CONTRACTS[0].required_columns
RAW_CONDITIONS_COLS = DATASET_CONTRACTS[1].required_columns
RAW_MEDICATIONS_COLS = DATASET_CONTRACTS[2].required_columns
RAW_OBSERVATIONS_COLS = DATASET_CONTRACTS[3].required_columns

NORM_TABLE_COLUMNS: Dict[str, Tuple[str, ...]] = {
    "patients": RAW_PATIENTS_COLS
    + ("death_status",)
    + PROVENANCE_COLS
    + NORM_META_COLS,
    "conditions": RAW_CONDITIONS_COLS
    + ("is_ongoing", "stop_status")
    + PROVENANCE_COLS
    + NORM_META_COLS,
    "medications": RAW_MEDICATIONS_COLS
    + (
        "is_ongoing",
        "stop_status",
        "normalized_generic_name",
        "normalized_ingredients",
        "is_combination",
        "medication_mapping_status",
        "medication_unresolved_reason",
    )
    + PROVENANCE_COLS
    + NORM_META_COLS,
    "observations": RAW_OBSERVATIONS_COLS
    + (
        "normalized_numeric_value",
        "canonical_unit",
        "unit_was_converted",
        "unit_status",
    )
    + PROVENANCE_COLS
    + NORM_META_COLS,
}


@dataclass
class NormalizationMonitorState:
    """Non-PII progress state for normalization execution."""

    run_id: Optional[str] = None
    current_stage: str = "idle"
    current_table: Optional[str] = None
    total_rows_processed: int = 0
    retained_rows: int = 0
    duplicates_removed: int = 0
    invalid_rejected: int = 0
    progress_percentage: float = 0.0
    duration_seconds: float = 0.0
    status: Literal["idle", "running", "completed", "failed"] = "idle"
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def load_normalization_status(status_path: Path) -> NormalizationMonitorState:
    """Load persisted normalization status or return default idle state."""
    if not status_path.exists() or not status_path.is_file():
        return NormalizationMonitorState()
    return NormalizationMonitorState(**json.loads(status_path.read_text(encoding="utf-8")))


class ClinicalNormalizationService:
    """Transforms ingested raw_* DuckDB tables into standardized norm_* tables."""

    def __init__(
        self,
        duckdb_path: Path,
        reports_dir: Path,
        chunk_size: int = 25000,
    ) -> None:
        self.duckdb_manager = DuckDBManager(duckdb_path)
        self.reports_dir = reports_dir
        self.chunk_size = chunk_size
        self.status_path = reports_dir / "normalization_status.json"
        self.audit = AuditLogger()

    def _save_status(self, state: NormalizationMonitorState) -> None:
        self.status_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.status_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(state.to_dict(), indent=2), encoding="utf-8")
        tmp.replace(self.status_path)

    def run_normalization(self, source_dataset: str = "duckdb:raw_*") -> NormalizationReportData:
        """Execute full Phase 2 normalization pipeline on ingested DuckDB tables."""
        run_id = f"norm_{uuid4().hex[:12]}"
        started_iso = datetime.now(timezone.utc).isoformat()
        start_perf = time.perf_counter()

        state = NormalizationMonitorState(
            run_id=run_id,
            current_stage="initializing",
            status="running",
        )
        self._save_status(state)
        self.audit.record(
            event_type="normalization_started",
            layer="data_normalization",
            outcome="started",
            detail=f"run_id={run_id}",
        )

        rule_versions = {
            "date_normalizer": DATE_NORMALIZATION_VERSION,
            "duplicate_detector": DUPLICATE_DETECTION_VERSION,
            "medication_normalizer": MEDICATION_MAPPING_VERSION,
            "lab_unit_normalizer": UNIT_MAPPING_VERSION,
            "missing_value_handler": MISSING_VALUE_POLICY_VERSION,
        }

        missing_tracker = MissingValueTracker()
        all_metrics: List[TableNormalizationMetrics] = []
        quality_inputs: List[Dict[str, int]] = []

        conn = self.duckdb_manager.connect()
        try:
            self.duckdb_manager.initialize_normalization_schema(conn, NORM_TABLE_COLUMNS)

            with NormalizationAuditWriter(self.reports_dir / "normalization_audit.csv") as audit_csv:
                stages = (
                    ("patients", "patients.csv", self._normalize_patients),
                    ("conditions", "conditions.csv", self._normalize_conditions),
                    ("medications", "medications.csv", self._normalize_medications),
                    ("observations", "observations.csv", self._normalize_observations),
                )

                for idx, (tbl, src_file, handler) in enumerate(stages):
                    state.current_stage = f"normalizing_{tbl}"
                    state.current_table = tbl
                    state.progress_percentage = round((idx / len(stages)) * 90.0, 2)
                    state.duration_seconds = round(time.perf_counter() - start_perf, 3)
                    self._save_status(state)

                    metrics, q_stats = handler(
                        conn=conn,
                        run_id=run_id,
                        normalized_at_utc=started_iso,
                        missing_tracker=missing_tracker,
                        audit_csv=audit_csv,
                    )
                    metrics.verify_accounting()
                    all_metrics.append(metrics)
                    quality_inputs.append(q_stats)

                    state.total_rows_processed += metrics.input_accepted_rows
                    state.retained_rows += metrics.normalized_retained_rows
                    state.duplicates_removed += metrics.duplicate_rows_removed
                    state.invalid_rejected += metrics.invalid_rows_rejected

                state.current_stage = "promoting_normalized_tables"
                state.current_table = None
                state.progress_percentage = 95.0
                state.duration_seconds = round(time.perf_counter() - start_perf, 3)
                self._save_status(state)

                med_metrics = next(m for m in all_metrics if m.table_name == "medications")
                quality_summary = compute_quality_summary(
                    table_stats=quality_inputs,
                    total_medications_retained=med_metrics.normalized_retained_rows,
                    unresolved_medications=med_metrics.medications_unresolved,
                )

                finished_iso = datetime.now(timezone.utc).isoformat()
                duration = time.perf_counter() - start_perf
                report = NormalizationReportData(
                    run_id=run_id,
                    started_at_utc=started_iso,
                    finished_at_utc=finished_iso,
                    duration_seconds=duration,
                    status="completed",
                    source_dataset=source_dataset,
                    rule_versions=rule_versions,
                    files=all_metrics,
                    totals={
                        "input_accepted_rows": sum(m.input_accepted_rows for m in all_metrics),
                        "normalized_retained_rows": sum(m.normalized_retained_rows for m in all_metrics),
                        "duplicate_rows_removed": sum(m.duplicate_rows_removed for m in all_metrics),
                        "invalid_rows_rejected": sum(m.invalid_rows_rejected for m in all_metrics),
                        "dates_normalized_count": sum(m.dates_normalized_count for m in all_metrics),
                        "unit_conversions_count": sum(m.unit_conversions_count for m in all_metrics),
                        "unknown_units_rejected": sum(m.unknown_units_rejected for m in all_metrics),
                        "medications_mapped_rxnorm": med_metrics.medications_mapped_rxnorm,
                        "medications_mapped_parsed": med_metrics.medications_mapped_parsed,
                        "medications_unresolved": med_metrics.medications_unresolved,
                        "combination_medications_count": med_metrics.combination_medications_count,
                    },
                    missing_value_statistics=missing_tracker.to_dict(),
                    quality_summary=quality_summary.to_dict(),
                )

                self.duckdb_manager.promote_normalized_tables(
                    conn,
                    ("patients", "conditions", "medications", "observations"),
                    report,
                )

            write_normalization_report(report, self.reports_dir / "normalization_report.json")
            state.current_stage = "completed"
            state.progress_percentage = 100.0
            state.duration_seconds = round(duration, 3)
            state.status = "completed"
            self._save_status(state)

            self.audit.record(
                event_type="normalization_completed",
                layer="data_normalization",
                outcome="success",
                detail=(
                    f"run_id={run_id} retained={report.totals['normalized_retained_rows']} "
                    f"dups={report.totals['duplicate_rows_removed']} "
                    f"rejected={report.totals['invalid_rows_rejected']}"
                ),
            )
            return report

        except Exception as exc:
            duration = time.perf_counter() - start_perf
            finished_iso = datetime.now(timezone.utc).isoformat()
            err_msg = f"Normalization failed: {exc.__class__.__name__}: {exc}"
            logger.error("Normalization run %s failed: %s", run_id, exc.__class__.__name__)
            failed_report = NormalizationReportData(
                run_id=run_id,
                started_at_utc=started_iso,
                finished_at_utc=finished_iso,
                duration_seconds=duration,
                status="failed",
                source_dataset=source_dataset,
                rule_versions=rule_versions,
                files=all_metrics,
                totals={
                    "input_accepted_rows": sum(m.input_accepted_rows for m in all_metrics),
                    "normalized_retained_rows": sum(m.normalized_retained_rows for m in all_metrics),
                    "duplicate_rows_removed": sum(m.duplicate_rows_removed for m in all_metrics),
                    "invalid_rows_rejected": sum(m.invalid_rows_rejected for m in all_metrics),
                },
                missing_value_statistics=missing_tracker.to_dict(),
                error_message=err_msg,
            )
            write_normalization_report(failed_report, self.reports_dir / "normalization_report.json")
            state.current_stage = "failed"
            state.status = "failed"
            state.duration_seconds = round(duration, 3)
            state.error_message = err_msg
            self._save_status(state)
            self.audit.record(
                event_type="normalization_failed",
                layer="data_normalization",
                outcome="failed",
                detail=f"run_id={run_id} error={exc.__class__.__name__}",
            )
            return failed_report
        finally:
            conn.close()

    def _normalize_patients(
        self,
        *,
        conn,
        run_id: str,
        normalized_at_utc: str,
        missing_tracker: MissingValueTracker,
        audit_csv: NormalizationAuditWriter,
    ) -> Tuple[TableNormalizationMetrics, Dict[str, int]]:
        metrics = TableNormalizationMetrics(source_file="patients.csv", table_name="patients")
        dup_detector = ExactDuplicateDetector()
        n_raw = len(RAW_PATIENTS_COLS)
        select_cols = ", ".join(f'"{c}"' for c in RAW_PATIENTS_COLS + PROVENANCE_COLS)
        read_cursor = conn.cursor()
        read_cursor.execute(
            f"SELECT {select_cols} FROM raw_patients ORDER BY _source_line_number"
        )
        missing_cells = 0

        while True:
            rows = read_cursor.fetchmany(self.chunk_size)
            if not rows:
                break
            batch: List[Tuple[object, ...]] = []
            for row in rows:
                metrics.input_accepted_rows += 1
                raw_vals = list(row[:n_raw])
                prov_vals = row[n_raw:]
                line_num = int(prov_vals[2])

                if dup_detector.check_and_register(raw_vals):
                    metrics.duplicate_rows_removed += 1
                    audit_csv.record(
                        "patients.csv",
                        line_num,
                        "exact_duplicate_removal",
                        "Exact duplicate patient record removed.",
                    )
                    continue

                birth_res = normalize_date_to_yyyy_mm_dd(raw_vals[1], allow_blank=False)
                death_res = normalize_date_to_yyyy_mm_dd(raw_vals[2], allow_blank=True)
                if not birth_res.is_valid or not death_res.is_valid:
                    metrics.invalid_rows_rejected += 1
                    metrics.invalid_dates_rejected += 1
                    audit_csv.record(
                        "patients.csv",
                        line_num,
                        "date_normalization",
                        birth_res.reason or death_res.reason or "Invalid patient date.",
                    )
                    continue

                if birth_res.was_transformed or death_res.was_transformed:
                    metrics.dates_normalized_count += 1

                raw_vals[1] = birth_res.normalized_value
                raw_vals[2] = death_res.normalized_value
                death_outcome = interpret_death_date(death_res.normalized_value)

                for col_name, val in zip(RAW_PATIENTS_COLS, raw_vals):
                    if val is None or str(val).strip() == "":
                        missing_tracker.record_blank("patients", col_name)
                        missing_cells += 1

                metrics.normalized_retained_rows += 1
                batch.append(
                    tuple(raw_vals)
                    + (death_outcome.status,)
                    + prov_vals
                    + (run_id, normalized_at_utc)
                )

            self.duckdb_manager.insert_norm_staging_chunk(
                conn, "patients", NORM_TABLE_COLUMNS["patients"], batch
            )

        return metrics, {
            "table_name": "patients",
            "expected_cells": metrics.normalized_retained_rows * n_raw,
            "missing_cells": missing_cells,
            "retained_rows": metrics.normalized_retained_rows,
            "invalid_rejected_rows": metrics.invalid_rows_rejected,
            "unresolved_rows": 0,
        }

    def _normalize_conditions(
        self,
        *,
        conn,
        run_id: str,
        normalized_at_utc: str,
        missing_tracker: MissingValueTracker,
        audit_csv: NormalizationAuditWriter,
    ) -> Tuple[TableNormalizationMetrics, Dict[str, int]]:
        metrics = TableNormalizationMetrics(source_file="conditions.csv", table_name="conditions")
        dup_detector = ExactDuplicateDetector()
        n_raw = len(RAW_CONDITIONS_COLS)
        select_cols = ", ".join(f'"{c}"' for c in RAW_CONDITIONS_COLS + PROVENANCE_COLS)
        read_cursor = conn.cursor()
        read_cursor.execute(
            f"SELECT {select_cols} FROM raw_conditions ORDER BY _source_line_number"
        )
        missing_cells = 0

        while True:
            rows = read_cursor.fetchmany(self.chunk_size)
            if not rows:
                break
            batch: List[Tuple[object, ...]] = []
            for row in rows:
                metrics.input_accepted_rows += 1
                raw_vals = list(row[:n_raw])
                prov_vals = row[n_raw:]
                line_num = int(prov_vals[2])

                if dup_detector.check_and_register(raw_vals):
                    metrics.duplicate_rows_removed += 1
                    audit_csv.record(
                        "conditions.csv",
                        line_num,
                        "exact_duplicate_removal",
                        "Exact duplicate condition record removed.",
                    )
                    continue

                start_res = normalize_date_to_yyyy_mm_dd(raw_vals[0], allow_blank=False)
                stop_res = normalize_date_to_yyyy_mm_dd(raw_vals[1], allow_blank=True)
                if not start_res.is_valid or not stop_res.is_valid:
                    metrics.invalid_rows_rejected += 1
                    metrics.invalid_dates_rejected += 1
                    audit_csv.record(
                        "conditions.csv",
                        line_num,
                        "date_normalization",
                        start_res.reason or stop_res.reason or "Invalid condition date.",
                    )
                    continue

                if start_res.was_transformed or stop_res.was_transformed:
                    metrics.dates_normalized_count += 1

                raw_vals[0] = start_res.normalized_value
                raw_vals[1] = stop_res.normalized_value
                stop_outcome = interpret_stop_date(stop_res.normalized_value)
                is_ongoing = stop_outcome.status == "ongoing"

                for col_name, val in zip(RAW_CONDITIONS_COLS, raw_vals):
                    if val is None or str(val).strip() == "":
                        missing_tracker.record_blank("conditions", col_name)
                        missing_cells += 1

                metrics.normalized_retained_rows += 1
                batch.append(
                    tuple(raw_vals)
                    + (is_ongoing, stop_outcome.status)
                    + prov_vals
                    + (run_id, normalized_at_utc)
                )

            self.duckdb_manager.insert_norm_staging_chunk(
                conn, "conditions", NORM_TABLE_COLUMNS["conditions"], batch
            )

        return metrics, {
            "table_name": "conditions",
            "expected_cells": metrics.normalized_retained_rows * n_raw,
            "missing_cells": missing_cells,
            "retained_rows": metrics.normalized_retained_rows,
            "invalid_rejected_rows": metrics.invalid_rows_rejected,
            "unresolved_rows": 0,
        }

    def _normalize_medications(
        self,
        *,
        conn,
        run_id: str,
        normalized_at_utc: str,
        missing_tracker: MissingValueTracker,
        audit_csv: NormalizationAuditWriter,
    ) -> Tuple[TableNormalizationMetrics, Dict[str, int]]:
        metrics = TableNormalizationMetrics(source_file="medications.csv", table_name="medications")
        dup_detector = ExactDuplicateDetector()
        n_raw = len(RAW_MEDICATIONS_COLS)
        select_cols = ", ".join(f'"{c}"' for c in RAW_MEDICATIONS_COLS + PROVENANCE_COLS)
        read_cursor = conn.cursor()
        read_cursor.execute(
            f"SELECT {select_cols} FROM raw_medications ORDER BY _source_line_number"
        )
        missing_cells = 0

        while True:
            rows = read_cursor.fetchmany(self.chunk_size)
            if not rows:
                break
            batch: List[Tuple[object, ...]] = []
            for row in rows:
                metrics.input_accepted_rows += 1
                raw_vals = list(row[:n_raw])
                prov_vals = row[n_raw:]
                line_num = int(prov_vals[2])

                if dup_detector.check_and_register(raw_vals):
                    metrics.duplicate_rows_removed += 1
                    audit_csv.record(
                        "medications.csv",
                        line_num,
                        "exact_duplicate_removal",
                        "Exact duplicate medication record removed.",
                    )
                    continue

                start_res = normalize_date_to_yyyy_mm_dd(raw_vals[0], allow_blank=False)
                stop_res = normalize_date_to_yyyy_mm_dd(raw_vals[1], allow_blank=True)
                if not start_res.is_valid or not stop_res.is_valid:
                    metrics.invalid_rows_rejected += 1
                    metrics.invalid_dates_rejected += 1
                    audit_csv.record(
                        "medications.csv",
                        line_num,
                        "date_normalization",
                        start_res.reason or stop_res.reason or "Invalid medication date.",
                    )
                    continue

                if start_res.was_transformed or stop_res.was_transformed:
                    metrics.dates_normalized_count += 1

                raw_vals[0] = start_res.normalized_value
                raw_vals[1] = stop_res.normalized_value
                stop_outcome = interpret_stop_date(stop_res.normalized_value)
                is_ongoing = stop_outcome.status == "ongoing"

                med_res = normalize_medication(raw_vals[5], raw_vals[6])
                if med_res.mapping_status == "mapped_rxnorm":
                    metrics.medications_mapped_rxnorm += 1
                elif med_res.mapping_status == "mapped_parsed":
                    metrics.medications_mapped_parsed += 1
                else:
                    metrics.medications_unresolved += 1
                    audit_csv.record(
                        "medications.csv",
                        line_num,
                        "medication_normalization",
                        med_res.unresolved_reason or "Unresolved medication mapping.",
                    )

                if med_res.is_combination:
                    metrics.combination_medications_count += 1

                for col_name, val in zip(RAW_MEDICATIONS_COLS, raw_vals):
                    if val is None or str(val).strip() == "":
                        missing_tracker.record_blank("medications", col_name)
                        missing_cells += 1

                metrics.normalized_retained_rows += 1
                batch.append(
                    tuple(raw_vals)
                    + (
                        is_ongoing,
                        stop_outcome.status,
                        med_res.normalized_generic_name,
                        "|".join(med_res.ingredients) if med_res.ingredients else None,
                        med_res.is_combination,
                        med_res.mapping_status,
                        med_res.unresolved_reason,
                    )
                    + prov_vals
                    + (run_id, normalized_at_utc)
                )

            self.duckdb_manager.insert_norm_staging_chunk(
                conn, "medications", NORM_TABLE_COLUMNS["medications"], batch
            )

        return metrics, {
            "table_name": "medications",
            "expected_cells": metrics.normalized_retained_rows * n_raw,
            "missing_cells": missing_cells,
            "retained_rows": metrics.normalized_retained_rows,
            "invalid_rejected_rows": metrics.invalid_rows_rejected,
            "unresolved_rows": metrics.medications_unresolved,
        }

    def _normalize_observations(
        self,
        *,
        conn,
        run_id: str,
        normalized_at_utc: str,
        missing_tracker: MissingValueTracker,
        audit_csv: NormalizationAuditWriter,
    ) -> Tuple[TableNormalizationMetrics, Dict[str, int]]:
        metrics = TableNormalizationMetrics(source_file="observations.csv", table_name="observations")
        dup_detector = ExactDuplicateDetector()
        n_raw = len(RAW_OBSERVATIONS_COLS)
        select_cols = ", ".join(f'"{c}"' for c in RAW_OBSERVATIONS_COLS + PROVENANCE_COLS)
        read_cursor = conn.cursor()
        read_cursor.execute(
            f"SELECT {select_cols} FROM raw_observations ORDER BY _source_line_number"
        )
        missing_cells = 0

        while True:
            rows = read_cursor.fetchmany(self.chunk_size)
            if not rows:
                break
            batch: List[Tuple[object, ...]] = []
            for row in rows:
                metrics.input_accepted_rows += 1
                raw_vals = list(row[:n_raw])
                prov_vals = row[n_raw:]
                line_num = int(prov_vals[2])

                if dup_detector.check_and_register(raw_vals):
                    metrics.duplicate_rows_removed += 1
                    audit_csv.record(
                        "observations.csv",
                        line_num,
                        "exact_duplicate_removal",
                        "Exact duplicate observation record removed.",
                    )
                    continue

                date_res = normalize_date_to_yyyy_mm_dd(raw_vals[0], allow_blank=False)
                if not date_res.is_valid:
                    metrics.invalid_rows_rejected += 1
                    metrics.invalid_dates_rejected += 1
                    audit_csv.record(
                        "observations.csv",
                        line_num,
                        "date_normalization",
                        date_res.reason or "Invalid observation date.",
                    )
                    continue

                unit_res = normalize_observation_unit(
                    loinc_code=str(raw_vals[3]),
                    raw_value=raw_vals[5],
                    raw_unit=raw_vals[6],
                    obs_type=str(raw_vals[7]),
                )
                if not unit_res.is_valid:
                    metrics.invalid_rows_rejected += 1
                    metrics.unknown_units_rejected += 1
                    audit_csv.record(
                        "observations.csv",
                        line_num,
                        "lab_unit_normalization",
                        unit_res.reason or "Unsupported observation unit.",
                    )
                    continue

                if date_res.was_transformed:
                    metrics.dates_normalized_count += 1
                if unit_res.was_converted:
                    metrics.unit_conversions_count += 1
                    audit_csv.record(
                        "observations.csv",
                        line_num,
                        "lab_unit_conversion",
                        f"Converted unit to canonical '{unit_res.canonical_unit}' for LOINC {raw_vals[3]}.",
                    )

                raw_vals[0] = date_res.normalized_value
                if unit_res.normalized_value_str is not None:
                    raw_vals[5] = unit_res.normalized_value_str
                unit_missing_info = interpret_observation_unit(str(raw_vals[7]), raw_vals[6])
                if unit_res.canonical_unit is not None:
                    raw_vals[6] = unit_res.canonical_unit
                elif unit_missing_info.status == "not_applicable":
                    raw_vals[6] = ""

                for col_name, val in zip(RAW_OBSERVATIONS_COLS, raw_vals):
                    if val is None or str(val).strip() == "":
                        missing_tracker.record_blank("observations", col_name)
                        missing_cells += 1

                metrics.normalized_retained_rows += 1
                batch.append(
                    tuple(raw_vals)
                    + (
                        unit_res.normalized_numeric_value,
                        unit_res.canonical_unit,
                        unit_res.was_converted,
                        unit_res.unit_status,
                    )
                    + prov_vals
                    + (run_id, normalized_at_utc)
                )

            self.duckdb_manager.insert_norm_staging_chunk(
                conn, "observations", NORM_TABLE_COLUMNS["observations"], batch
            )

        return metrics, {
            "table_name": "observations",
            "expected_cells": metrics.normalized_retained_rows * n_raw,
            "missing_cells": missing_cells,
            "retained_rows": metrics.normalized_retained_rows,
            "invalid_rejected_rows": metrics.invalid_rows_rejected,
            "unresolved_rows": 0,
        }

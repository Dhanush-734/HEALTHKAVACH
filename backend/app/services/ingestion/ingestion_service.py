"""Core Phase 1 clinical data ingestion orchestrator."""

from datetime import datetime, timezone
import logging
from pathlib import Path
import time
from typing import Dict, List, Tuple
from uuid import uuid4

from app.services.audit import AuditLogger
from app.services.database import DuckDBManager
from app.services.ingestion.csv_loader import stream_csv_chunks
from app.services.ingestion.date_validator import is_valid_clinical_date
from app.services.ingestion.ingestion_monitor import IngestionMonitor
from app.services.ingestion.ingestion_report import (
    FileIngestionMetrics,
    IngestionReportData,
    write_ingestion_report,
)
from app.services.ingestion.patient_validator import PatientRegistry
from app.services.ingestion.rejection_manager import RejectionManager
from app.services.ingestion.schema_validator import TABLE_SPECS, TableIngestionSpec
from app.services.ingestion.validator import validate_dataset_folder

logger = logging.getLogger("cliniq.ingestion")


class ClinicalIngestionService:
    """Orchestrates schema validation, chunked ingestion, rejection logging, and DuckDB storage."""

    def __init__(
        self,
        duckdb_path: Path,
        reports_dir: Path,
        chunk_size: int = 25000,
    ) -> None:
        self.duckdb_manager = DuckDBManager(duckdb_path)
        self.reports_dir = reports_dir
        self.chunk_size = chunk_size
        self.monitor = IngestionMonitor(reports_dir / "ingestion_status.json")
        self.audit = AuditLogger()

    def run_ingestion(self, data_dir: str | Path) -> IngestionReportData:
        """Execute full Phase 1 ingestion pipeline on data_dir."""
        run_id = f"run_{uuid4().hex[:12]}"
        started_dt = datetime.now(timezone.utc)
        started_iso = started_dt.isoformat()
        start_perf = time.perf_counter()

        self.audit.record(
            event_type="ingestion_started",
            layer="data_ingestion",
            outcome="started",
            detail=f"run_id={run_id}",
        )
        self.monitor.update(
            run_id=run_id,
            current_stage="validating_schema",
            current_file=None,
            total_rows_processed=0,
            accepted_rows=0,
            rejected_rows=0,
            progress_percentage=0.0,
            duration_seconds=0.0,
            status="running",
        )

        validation = validate_dataset_folder(data_dir)
        if not validation.is_valid:
            duration = time.perf_counter() - start_perf
            finished_iso = datetime.now(timezone.utc).isoformat()
            err_msg = "; ".join(validation.errors) or "Dataset folder validation failed."
            failed_report = self._build_report(
                run_id=run_id,
                started_iso=started_iso,
                finished_iso=finished_iso,
                duration=duration,
                status="failed",
                file_metrics=[],
                error_message=err_msg,
            )
            write_ingestion_report(failed_report, self.reports_dir / "ingestion_report.json")
            self.monitor.update(
                current_stage="failed",
                current_file=None,
                duration_seconds=duration,
                status="failed",
                error_message=err_msg,
            )
            self.audit.record(
                event_type="ingestion_failed",
                layer="data_ingestion",
                outcome="failed",
                detail="schema_validation_failed",
            )
            return failed_report

        dataset_path = Path(validation.folder_path)
        patient_registry = PatientRegistry()
        all_metrics: List[FileIngestionMetrics] = []
        total_processed = 0
        total_accepted = 0
        total_rejected = 0

        conn = self.duckdb_manager.connect()
        try:
            self.duckdb_manager.initialize_ingestion_schema(conn)
            self.duckdb_manager.clear_staging(conn)

            total_specs = len(TABLE_SPECS)
            with RejectionManager(self.reports_dir / "rejected_rows.csv") as rejections:
                for idx, spec in enumerate(TABLE_SPECS):
                    self.monitor.update(
                        current_stage=f"ingesting_{spec.table_name}",
                        current_file=spec.filename,
                        total_rows_processed=total_processed,
                        accepted_rows=total_accepted,
                        rejected_rows=total_rejected,
                        progress_percentage=(idx / total_specs) * 90.0,
                        duration_seconds=time.perf_counter() - start_perf,
                    )

                    metrics = self._process_single_file(
                        conn=conn,
                        csv_path=dataset_path / spec.filename,
                        spec=spec,
                        run_id=run_id,
                        ingested_at_utc=started_iso,
                        patient_registry=patient_registry,
                        rejections=rejections,
                    )
                    metrics.verify_accounting()
                    all_metrics.append(metrics)

                    total_processed += metrics.total_input_rows
                    total_accepted += metrics.accepted_rows
                    total_rejected += metrics.rejected_rows

                self.monitor.update(
                    current_stage="promoting_to_duckdb",
                    current_file=None,
                    total_rows_processed=total_processed,
                    accepted_rows=total_accepted,
                    rejected_rows=total_rejected,
                    progress_percentage=95.0,
                    duration_seconds=time.perf_counter() - start_perf,
                )

                finished_iso = datetime.now(timezone.utc).isoformat()
                duration = time.perf_counter() - start_perf
                report = self._build_report(
                    run_id=run_id,
                    started_iso=started_iso,
                    finished_iso=finished_iso,
                    duration=duration,
                    status="completed",
                    file_metrics=all_metrics,
                )
                self.duckdb_manager.promote_staging_to_accepted(conn, report)

            write_ingestion_report(report, self.reports_dir / "ingestion_report.json")
            self.monitor.update(
                current_stage="completed",
                current_file=None,
                total_rows_processed=total_processed,
                accepted_rows=total_accepted,
                rejected_rows=total_rejected,
                progress_percentage=100.0,
                duration_seconds=duration,
                status="completed",
            )
            self.audit.record(
                event_type="ingestion_completed",
                layer="data_ingestion",
                outcome="success",
                detail=f"run_id={run_id} accepted={total_accepted} rejected={total_rejected}",
            )
            return report

        except Exception as exc:
            duration = time.perf_counter() - start_perf
            finished_iso = datetime.now(timezone.utc).isoformat()
            err_msg = f"Ingestion failed: {exc.__class__.__name__}: {exc}"
            logger.error("Ingestion run %s failed: %s", run_id, exc.__class__.__name__)
            failed_report = self._build_report(
                run_id=run_id,
                started_iso=started_iso,
                finished_iso=finished_iso,
                duration=duration,
                status="failed",
                file_metrics=all_metrics,
                error_message=err_msg,
            )
            write_ingestion_report(failed_report, self.reports_dir / "ingestion_report.json")
            self.monitor.update(
                current_stage="failed",
                current_file=None,
                total_rows_processed=total_processed,
                accepted_rows=total_accepted,
                rejected_rows=total_rejected,
                duration_seconds=duration,
                status="failed",
                error_message=err_msg,
            )
            self.audit.record(
                event_type="ingestion_failed",
                layer="data_ingestion",
                outcome="failed",
                detail=f"run_id={run_id} error={exc.__class__.__name__}",
            )
            return failed_report
        finally:
            conn.close()

    def _process_single_file(
        self,
        *,
        conn,
        csv_path: Path,
        spec: TableIngestionSpec,
        run_id: str,
        ingested_at_utc: str,
        patient_registry: PatientRegistry,
        rejections: RejectionManager,
    ) -> FileIngestionMetrics:
        """Stream, validate, and stage a single CSV file in memory-bounded chunks."""
        metrics = FileIngestionMetrics(source_file=spec.filename)
        col_index: Dict[str, int] = {col: i for i, col in enumerate(spec.columns)}
        required_indices = [(col, col_index[col]) for col in spec.required_columns]
        date_indices = [
            (col, col_index[col], col not in spec.required_columns)
            for col in spec.date_columns
        ]
        patient_idx = col_index[spec.patient_id_column]

        for chunk in stream_csv_chunks(csv_path, spec.columns, chunk_size=self.chunk_size):
            accepted_rows_batch: List[Tuple[object, ...]] = []

            for item in chunk:
                metrics.total_input_rows += 1

                if item.malformed_reason is not None or item.raw_values is None:
                    metrics.rejected_rows += 1
                    metrics.malformed_row_count += 1
                    rejections.record(
                        source_file=spec.filename,
                        source_line_number=item.line_number,
                        rejection_reason=item.malformed_reason or "Malformed CSV row",
                        rejection_category="malformed_row",
                    )
                    continue

                row = item.raw_values

                # 1. Required fields check
                missing_cols = [
                    col_name for col_name, idx in required_indices if row[idx].strip() == ""
                ]
                if missing_cols:
                    metrics.rejected_rows += 1
                    metrics.missing_required_field_count += 1
                    rejections.record(
                        source_file=spec.filename,
                        source_line_number=item.line_number,
                        rejection_reason=f"Missing required field(s): {', '.join(missing_cols)}",
                        rejection_category="missing_required_field",
                    )
                    continue

                # 2. Date validation (preserves original string values)
                invalid_date_cols = [
                    col_name
                    for col_name, idx, allow_blank in date_indices
                    if not is_valid_clinical_date(row[idx], allow_blank=allow_blank)
                ]
                if invalid_date_cols:
                    metrics.rejected_rows += 1
                    metrics.invalid_date_count += 1
                    rejections.record(
                        source_file=spec.filename,
                        source_line_number=item.line_number,
                        rejection_reason=(
                            f"Invalid or impossible date in column(s): "
                            f"{', '.join(invalid_date_cols)}"
                        ),
                        rejection_category="invalid_date",
                    )
                    continue

                # 3. Patient reference check
                patient_id = row[patient_idx]
                if spec.is_patient_master:
                    patient_registry.register(patient_id)
                elif not patient_registry.is_known(patient_id):
                    metrics.rejected_rows += 1
                    metrics.unknown_patient_count += 1
                    rejections.record(
                        source_file=spec.filename,
                        source_line_number=item.line_number,
                        rejection_reason="Referenced patient identifier not found in accepted patients",
                        rejection_category="unknown_patient",
                    )
                    continue

                metrics.accepted_rows += 1
                accepted_rows_batch.append(
                    tuple(row) + (run_id, spec.filename, item.line_number, ingested_at_utc)
                )

            if accepted_rows_batch:
                self.duckdb_manager.insert_staging_chunk(
                    conn=conn,
                    table_name=spec.table_name,
                    columns=spec.columns,
                    rows=accepted_rows_batch,
                )

        return metrics

    @staticmethod
    def _build_report(
        *,
        run_id: str,
        started_iso: str,
        finished_iso: str,
        duration: float,
        status: str,
        file_metrics: List[FileIngestionMetrics],
        error_message: str | None = None,
    ) -> IngestionReportData:
        totals = {
            "total_input_rows": sum(m.total_input_rows for m in file_metrics),
            "accepted_rows": sum(m.accepted_rows for m in file_metrics),
            "rejected_rows": sum(m.rejected_rows for m in file_metrics),
        }
        categories = {
            "missing_required_field": sum(m.missing_required_field_count for m in file_metrics),
            "invalid_date": sum(m.invalid_date_count for m in file_metrics),
            "unknown_patient": sum(m.unknown_patient_count for m in file_metrics),
            "malformed_row": sum(m.malformed_row_count for m in file_metrics),
        }
        validation_summary = {
            "patients.csv": "Required: Id, BIRTHDATE; Dates: BIRTHDATE, DEATHDATE (blank DEATHDATE allowed)",
            "conditions.csv": "Required: START, PATIENT, CODE, DESCRIPTION; Dates: START, STOP (blank STOP allowed); Patient FK: Id",
            "medications.csv": "Required: START, PATIENT, CODE, DESCRIPTION; Dates: START, STOP (blank STOP allowed); Patient FK: Id",
            "observations.csv": "Required: DATE, PATIENT, CODE, DESCRIPTION, VALUE, TYPE; Dates: DATE; Patient FK: Id",
        }
        return IngestionReportData(
            run_id=run_id,
            started_at_utc=started_iso,
            finished_at_utc=finished_iso,
            duration_seconds=duration,
            status=status,
            source_files=[spec.filename for spec in TABLE_SPECS],
            files=file_metrics,
            totals=totals,
            rejection_categories=categories,
            validation_summary=validation_summary,
            error_message=error_message,
        )

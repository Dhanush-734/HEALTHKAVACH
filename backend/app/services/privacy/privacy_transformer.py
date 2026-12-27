"""Core Phase 3 Privacy Shield & Clinical Data Protection orchestrator."""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import time
from typing import Any, Dict, List, Literal, Optional, Tuple
from uuid import uuid4

from app.services.audit import AuditLogger
from app.services.database import DuckDBManager
from app.services.privacy.age_calculator import calculate_age_at_date
from app.services.privacy.date_shift import PatientDateShifter
from app.services.privacy.hmac_identity import (
    PRIVACY_TRANSFORMATION_VERSION,
    HmacPseudonymizer,
    resolve_hmac_secret,
)
from app.services.privacy.identifier_detector import IDENTIFIER_POLICIES
from app.services.privacy.leak_detector import (
    build_identifier_index_from_norm_patients,
    scan_for_privacy_leaks,
)
from app.services.privacy.privacy_report import (
    PrivacyReportData,
    write_privacy_report,
)
from app.services.privacy.privacy_validator import verify_privacy_transformation

logger = logging.getLogger("cliniq.privacy")

SECURE_TABLE_COLUMNS: Dict[str, Tuple[str, ...]] = {
    "patients": (
        "patient_id",
        "DEATHDATE",
        "death_status",
        "MARITAL",
        "RACE",
        "ETHNICITY",
        "GENDER",
        "STATE",
        "HEALTHCARE_EXPENSES",
        "HEALTHCARE_COVERAGE",
        "age_at_first_metformin",
        "age_capped_90",
        "_privacy_run_id",
    ),
    "conditions": (
        "patient_id",
        "encounter_id",
        "START",
        "STOP",
        "CODE",
        "DESCRIPTION",
        "is_ongoing",
        "stop_status",
        "_privacy_run_id",
    ),
    "medications": (
        "patient_id",
        "payer_id",
        "encounter_id",
        "START",
        "STOP",
        "CODE",
        "DESCRIPTION",
        "BASE_COST",
        "PAYER_COVERAGE",
        "DISPENSES",
        "TOTALCOST",
        "REASONCODE",
        "REASONDESCRIPTION",
        "is_ongoing",
        "stop_status",
        "normalized_generic_name",
        "normalized_ingredients",
        "is_combination",
        "medication_mapping_status",
        "_privacy_run_id",
    ),
    "observations": (
        "patient_id",
        "encounter_id",
        "DATE",
        "CODE",
        "DESCRIPTION",
        "VALUE",
        "UNITS",
        "TYPE",
        "normalized_numeric_value",
        "canonical_unit",
        "unit_was_converted",
        "unit_status",
        "_privacy_run_id",
    ),
}


@dataclass
class PrivacyMonitorState:
    """Non-PII status snapshot for Phase 3 privacy transformation."""

    run_id: Optional[str] = None
    current_stage: str = "idle"
    status: Literal["idle", "running", "completed", "failed"] = "idle"
    pseudonymized_patients: int = 0
    leak_scan_passed: Optional[bool] = None
    duration_seconds: float = 0.0
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def load_privacy_status(status_path: Path) -> PrivacyMonitorState:
    """Load persisted privacy status or return default idle state."""
    if not status_path.exists() or not status_path.is_file():
        return PrivacyMonitorState()
    return PrivacyMonitorState(**json.loads(status_path.read_text(encoding="utf-8")))


class PrivacyShieldService:
    """Transforms norm_* tables into pseudonymized, date-shifted secure_* DuckDB tables."""

    def __init__(
        self,
        duckdb_path: Path,
        reports_dir: Path,
        hmac_secret: Optional[str] = None,
        chunk_size: int = 25000,
    ) -> None:
        self.duckdb_manager = DuckDBManager(duckdb_path)
        self.reports_dir = reports_dir
        self._explicit_secret = hmac_secret
        self.chunk_size = chunk_size
        self.status_path = reports_dir / "privacy_status.json"
        self.audit = AuditLogger()

    def _save_status(self, state: PrivacyMonitorState) -> None:
        self.status_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.status_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(state.to_dict(), indent=2), encoding="utf-8")
        tmp.replace(self.status_path)

    def run_privacy_shield(self) -> PrivacyReportData:
        """Execute full Phase 3 privacy transformation and leak verification."""
        run_id = f"priv_{uuid4().hex[:12]}"
        started_iso = datetime.now(timezone.utc).isoformat()
        start_perf = time.perf_counter()

        state = PrivacyMonitorState(run_id=run_id, current_stage="initializing", status="running")
        self._save_status(state)
        self.audit.record(
            event_type="privacy_started",
            layer="privacy_security",
            outcome="started",
            detail=f"run_id={run_id}",
        )

        # Resolve secret without ever logging or storing it
        secret = resolve_hmac_secret(self._explicit_secret)
        pseudonymizer = HmacPseudonymizer(secret)
        date_shifter = PatientDateShifter(secret)

        id_counts: Dict[str, int] = {"patient": 0, "encounter": 0, "payer": 0}
        personal_fields_removed_count = 0
        birth_dates_removed_count = 0
        ages_calculated_count = 0
        ages_capped_at_90_count = 0
        dates_shifted_count = 0
        table_counts: Dict[str, int] = {}

        conn = self.duckdb_manager.connect()
        try:
            self.duckdb_manager.initialize_privacy_schema(conn, SECURE_TABLE_COLUMNS)

            # 1. Pre-compute earliest metformin START date per original patient ID (unshifted)
            state.current_stage = "computing_first_metformin_dates"
            self._save_status(state)
            first_met_rows = conn.execute(
                """
                SELECT PATIENT, MIN(START)
                FROM norm_medications
                WHERE normalized_generic_name = 'metformin'
                   OR LOWER(COALESCE(normalized_ingredients, '')) LIKE '%metformin%'
                GROUP BY PATIENT
                """
            ).fetchall()
            first_met_map: Dict[str, str] = {
                str(pid): str(start_dt) for pid, start_dt in first_met_rows if pid and start_dt
            }

            # 2. Transform norm_patients -> stg_secure_patients
            state.current_stage = "transforming_patients"
            self._save_status(state)
            n_personal_cols = len(IDENTIFIER_POLICIES["patients"].removed_personal_columns)
            read_cur = conn.cursor()
            read_cur.execute(
                """
                SELECT "Id", "BIRTHDATE", "DEATHDATE", "death_status",
                       "MARITAL", "RACE", "ETHNICITY", "GENDER", "STATE",
                       "HEALTHCARE_EXPENSES", "HEALTHCARE_COVERAGE"
                FROM norm_patients
                """
            )
            p_count = 0
            while True:
                rows = read_cur.fetchmany(self.chunk_size)
                if not rows:
                    break
                batch: List[Tuple[object, ...]] = []
                for row in rows:
                    (
                        orig_id,
                        birthdate,
                        deathdate,
                        death_status,
                        marital,
                        race,
                        ethnicity,
                        gender,
                        state_val,
                        expenses,
                        coverage,
                    ) = row

                    pseudo_id = pseudonymizer.pseudonymize(orig_id, "patient")
                    id_counts["patient"] += 1

                    age_res = calculate_age_at_date(birthdate, first_met_map.get(str(orig_id)))
                    if age_res.status == "calculated":
                        ages_calculated_count += 1
                    if age_res.is_capped_at_90:
                        ages_capped_at_90_count += 1

                    if birthdate is not None and str(birthdate).strip():
                        birth_dates_removed_count += 1
                    personal_fields_removed_count += n_personal_cols

                    shifted_death = date_shifter.shift_date(str(orig_id), deathdate)
                    if shifted_death is not None:
                        dates_shifted_count += 1

                    p_count += 1
                    batch.append(
                        (
                            pseudo_id,
                            shifted_death,
                            death_status,
                            marital,
                            race,
                            ethnicity,
                            gender,
                            state_val,
                            expenses,
                            coverage,
                            age_res.age,
                            age_res.is_capped_at_90,
                            run_id,
                        )
                    )
                self.duckdb_manager.insert_secure_staging_chunk(
                    conn, "patients", SECURE_TABLE_COLUMNS["patients"], batch
                )
            table_counts["patients"] = p_count

            # 3. Transform norm_conditions -> stg_secure_conditions
            state.current_stage = "transforming_conditions"
            self._save_status(state)
            read_cur = conn.cursor()
            read_cur.execute(
                """
                SELECT "PATIENT", "ENCOUNTER", "START", "STOP",
                       "CODE", "DESCRIPTION", "is_ongoing", "stop_status"
                FROM norm_conditions
                """
            )
            c_count = 0
            while True:
                rows = read_cur.fetchmany(self.chunk_size)
                if not rows:
                    break
                batch = []
                for pat, enc, start_d, stop_d, code, desc, is_ongoing, stop_status in rows:
                    pseudo_pat = pseudonymizer.pseudonymize(pat, "patient")
                    pseudo_enc = pseudonymizer.pseudonymize(enc, "encounter")
                    id_counts["patient"] += 1
                    if pseudo_enc:
                        id_counts["encounter"] += 1
                    s_start = date_shifter.shift_date(str(pat), start_d)
                    s_stop = date_shifter.shift_date(str(pat), stop_d)
                    if s_start:
                        dates_shifted_count += 1
                    if s_stop:
                        dates_shifted_count += 1
                    c_count += 1
                    batch.append(
                        (
                            pseudo_pat,
                            pseudo_enc,
                            s_start,
                            s_stop,
                            code,
                            desc,
                            is_ongoing,
                            stop_status,
                            run_id,
                        )
                    )
                self.duckdb_manager.insert_secure_staging_chunk(
                    conn, "conditions", SECURE_TABLE_COLUMNS["conditions"], batch
                )
            table_counts["conditions"] = c_count

            # 4. Transform norm_medications -> stg_secure_medications
            state.current_stage = "transforming_medications"
            self._save_status(state)
            read_cur = conn.cursor()
            read_cur.execute(
                """
                SELECT "PATIENT", "PAYER", "ENCOUNTER", "START", "STOP",
                       "CODE", "DESCRIPTION", "BASE_COST", "PAYER_COVERAGE",
                       "DISPENSES", "TOTALCOST", "REASONCODE", "REASONDESCRIPTION",
                       "is_ongoing", "stop_status", "normalized_generic_name",
                       "normalized_ingredients", "is_combination", "medication_mapping_status"
                FROM norm_medications
                """
            )
            m_count = 0
            while True:
                rows = read_cur.fetchmany(self.chunk_size)
                if not rows:
                    break
                batch = []
                for row in rows:
                    (
                        pat,
                        payer,
                        enc,
                        start_d,
                        stop_d,
                        code,
                        desc,
                        base_cost,
                        payer_cov,
                        dispenses,
                        totalcost,
                        reason_code,
                        reason_desc,
                        is_ongoing,
                        stop_status,
                        norm_gen,
                        norm_ing,
                        is_combo,
                        map_status,
                    ) = row
                    pseudo_pat = pseudonymizer.pseudonymize(pat, "patient")
                    pseudo_pay = pseudonymizer.pseudonymize(payer, "payer")
                    pseudo_enc = pseudonymizer.pseudonymize(enc, "encounter")
                    id_counts["patient"] += 1
                    if pseudo_pay:
                        id_counts["payer"] += 1
                    if pseudo_enc:
                        id_counts["encounter"] += 1
                    s_start = date_shifter.shift_date(str(pat), start_d)
                    s_stop = date_shifter.shift_date(str(pat), stop_d)
                    if s_start:
                        dates_shifted_count += 1
                    if s_stop:
                        dates_shifted_count += 1
                    m_count += 1
                    batch.append(
                        (
                            pseudo_pat,
                            pseudo_pay,
                            pseudo_enc,
                            s_start,
                            s_stop,
                            code,
                            desc,
                            base_cost,
                            payer_cov,
                            dispenses,
                            totalcost,
                            reason_code,
                            reason_desc,
                            is_ongoing,
                            stop_status,
                            norm_gen,
                            norm_ing,
                            is_combo,
                            map_status,
                            run_id,
                        )
                    )
                self.duckdb_manager.insert_secure_staging_chunk(
                    conn, "medications", SECURE_TABLE_COLUMNS["medications"], batch
                )
            table_counts["medications"] = m_count

            # 5. Transform norm_observations -> stg_secure_observations
            state.current_stage = "transforming_observations"
            self._save_status(state)
            read_cur = conn.cursor()
            read_cur.execute(
                """
                SELECT "PATIENT", "ENCOUNTER", "DATE", "CODE", "DESCRIPTION",
                       "VALUE", "UNITS", "TYPE", "normalized_numeric_value",
                       "canonical_unit", "unit_was_converted", "unit_status"
                FROM norm_observations
                """
            )
            o_count = 0
            while True:
                rows = read_cur.fetchmany(self.chunk_size)
                if not rows:
                    break
                batch = []
                for (
                    pat,
                    enc,
                    obs_d,
                    code,
                    desc,
                    val,
                    units,
                    obs_type,
                    norm_num,
                    canon_unit,
                    unit_conv,
                    unit_status,
                ) in rows:
                    pseudo_pat = pseudonymizer.pseudonymize(pat, "patient")
                    pseudo_enc = pseudonymizer.pseudonymize(enc, "encounter")
                    id_counts["patient"] += 1
                    if pseudo_enc:
                        id_counts["encounter"] += 1
                    s_obs = date_shifter.shift_date(str(pat), obs_d)
                    if s_obs:
                        dates_shifted_count += 1
                    o_count += 1
                    batch.append(
                        (
                            pseudo_pat,
                            pseudo_enc,
                            s_obs,
                            code,
                            desc,
                            val,
                            units,
                            obs_type,
                            norm_num,
                            canon_unit,
                            unit_conv,
                            unit_status,
                            run_id,
                        )
                    )
                self.duckdb_manager.insert_secure_staging_chunk(
                    conn, "observations", SECURE_TABLE_COLUMNS["observations"], batch
                )
            table_counts["observations"] = o_count

            # 6. Promote staging -> secure_* atomically
            state.current_stage = "promoting_secure_tables"
            self._save_status(state)
            finished_iso = datetime.now(timezone.utc).isoformat()
            duration = time.perf_counter() - start_perf

            prelim_report = PrivacyReportData(
                run_id=run_id,
                started_at_utc=started_iso,
                finished_at_utc=finished_iso,
                duration_seconds=duration,
                status="completed",
                privacy_transformation_version=PRIVACY_TRANSFORMATION_VERSION,
                pseudonymized_patients=p_count,
                identifiers_replaced_by_category=id_counts,
                personal_fields_removed_count=personal_fields_removed_count,
                birth_dates_removed_count=birth_dates_removed_count,
                ages_calculated_count=ages_calculated_count,
                ages_capped_at_90_count=ages_capped_at_90_count,
                dates_shifted_count=dates_shifted_count,
                table_counts=table_counts,
                leak_scan={"passed": True},
            )
            self.duckdb_manager.promote_secure_tables(
                conn,
                ("patients", "conditions", "medications", "observations"),
                prelim_report,
            )

            # 7. Verify privacy invariants and run automated leak scan
            state.current_stage = "verifying_privacy_and_leaks"
            self._save_status(state)
            validation_checks = verify_privacy_transformation(conn)

            id_index = build_identifier_index_from_norm_patients(conn)
            report_path = self.reports_dir / "privacy_report.json"
            prelim_report.validation_checks = validation_checks
            write_privacy_report(prelim_report, report_path)

            artifact_paths = [
                p
                for p in (
                    list(self.reports_dir.glob("*.json"))
                    + list(self.reports_dir.glob("*.csv"))
                    + list(self.reports_dir.glob("*.log"))
                )
            ]
            leak_result = scan_for_privacy_leaks(
                conn=conn,
                index=id_index,
                artifact_paths=artifact_paths,
            )

            final_duration = time.perf_counter() - start_perf
            final_status: Literal["completed", "failed"] = (
                "completed"
                if leak_result.passed and validation_checks.get("research_answer_invariance", False)
                else "failed"
            )
            final_error = None
            if not leak_result.passed:
                final_error = f"Privacy leak scan detected {leak_result.total_findings} finding(s)."
            elif not validation_checks.get("research_answer_invariance", False):
                final_error = "Research answer invariance check failed."

            final_report = PrivacyReportData(
                run_id=run_id,
                started_at_utc=started_iso,
                finished_at_utc=datetime.now(timezone.utc).isoformat(),
                duration_seconds=final_duration,
                status=final_status,
                privacy_transformation_version=PRIVACY_TRANSFORMATION_VERSION,
                pseudonymized_patients=p_count,
                identifiers_replaced_by_category=id_counts,
                personal_fields_removed_count=personal_fields_removed_count,
                birth_dates_removed_count=birth_dates_removed_count,
                ages_calculated_count=ages_calculated_count,
                ages_capped_at_90_count=ages_capped_at_90_count,
                dates_shifted_count=dates_shifted_count,
                table_counts=table_counts,
                leak_scan=leak_result.to_dict(),
                validation_checks=validation_checks,
                error_message=final_error,
            )
            write_privacy_report(final_report, report_path)

            conn.execute(
                "UPDATE privacy_runs SET status = ?, leak_scan_passed = ? WHERE run_id = ?",
                [final_status, leak_result.passed, run_id],
            )

            state.current_stage = final_status
            state.status = final_status
            state.pseudonymized_patients = p_count
            state.leak_scan_passed = leak_result.passed
            state.duration_seconds = round(final_duration, 3)
            state.error_message = final_error
            self._save_status(state)

            self.audit.record(
                event_type=f"privacy_{final_status}",
                layer="privacy_security",
                outcome="success" if final_status == "completed" else "failed",
                detail=f"run_id={run_id} patients={p_count} leak_passed={leak_result.passed}",
            )
            return final_report

        except Exception as exc:
            duration = time.perf_counter() - start_perf
            err_msg = f"Privacy transformation failed: {exc.__class__.__name__}: {exc}"
            logger.error("Privacy run %s failed: %s", run_id, exc.__class__.__name__)
            failed_report = PrivacyReportData(
                run_id=run_id,
                started_at_utc=started_iso,
                finished_at_utc=datetime.now(timezone.utc).isoformat(),
                duration_seconds=duration,
                status="failed",
                privacy_transformation_version=PRIVACY_TRANSFORMATION_VERSION,
                pseudonymized_patients=0,
                identifiers_replaced_by_category=id_counts,
                personal_fields_removed_count=personal_fields_removed_count,
                birth_dates_removed_count=birth_dates_removed_count,
                ages_calculated_count=ages_calculated_count,
                ages_capped_at_90_count=ages_capped_at_90_count,
                dates_shifted_count=dates_shifted_count,
                table_counts=table_counts,
                error_message=err_msg,
            )
            write_privacy_report(failed_report, self.reports_dir / "privacy_report.json")
            state.current_stage = "failed"
            state.status = "failed"
            state.duration_seconds = round(duration, 3)
            state.error_message = err_msg
            self._save_status(state)
            self.audit.record(
                event_type="privacy_failed",
                layer="privacy_security",
                outcome="failed",
                detail=f"run_id={run_id} error={exc.__class__.__name__}",
            )
            return failed_report
        finally:
            conn.close()

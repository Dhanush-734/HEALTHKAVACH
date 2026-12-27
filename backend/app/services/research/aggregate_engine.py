"""Parameterized aggregate query engine on secure_* DuckDB tables."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

from app.services.database import DuckDBManager
from app.services.research.disclosure_guard import ProtectedCount
from app.services.research.query_ledger import DisclosureDecision, QueryLedger
from app.services.research.query_validator import (
    ALLOWED_OPERATORS,
    enforce_refinement_limit,
    validate_code,
    validate_gender,
    validate_medication_name,
    validate_operator,
    validate_state,
)


@dataclass(frozen=True)
class AggregateQueryResult:
    """Privacy-safe aggregate query response."""

    query_type: str
    criteria: Dict[str, Any]
    patient_count: Optional[int]
    suppressed: bool
    suppression_reason: Optional[str]
    disclosure_decision: str
    minimum_threshold: int


class AggregateQueryEngine:
    """Executes parameterized aggregate patient-count queries on secure_* tables."""

    def __init__(
        self,
        duckdb_path: Path,
        ledger_path: Path,
        min_threshold: int = 10,
    ) -> None:
        self.duckdb_manager = DuckDBManager(duckdb_path)
        self.ledger = QueryLedger(ledger_path=ledger_path, min_threshold=min_threshold)

    def count_by_diagnosis(
        self,
        *,
        code: str,
        gender: Optional[str] = None,
        state: Optional[str] = None,
    ) -> AggregateQueryResult:
        """Count distinct secure patients matching a SNOMED diagnosis code."""
        clean_code = validate_code(code, "code")
        clean_gender = validate_gender(gender)
        clean_state = validate_state(state)
        ref_keys = enforce_refinement_limit(clean_gender, clean_state)

        where_clauses = ["c.CODE = ?"]
        params: list[Any] = [clean_code]
        if clean_gender:
            where_clauses.append("p.GENDER = ?")
            params.append(clean_gender)
        if clean_state:
            where_clauses.append("LOWER(p.STATE) = LOWER(?)")
            params.append(clean_state)

        sql = f"""
            SELECT COUNT(DISTINCT c.patient_id)
            FROM secure_conditions c
            JOIN secure_patients p ON c.patient_id = p.patient_id
            WHERE {' AND '.join(where_clauses)}
        """
        with self.duckdb_manager.thread_lock():
            conn = self.duckdb_manager.connect_read_only()
            try:
                raw_count = int(conn.execute(sql, params).fetchone()[0])
            finally:
                conn.close()

        criteria = {"code": clean_code, "gender": clean_gender, "state": clean_state}
        protected, decision = self.ledger.evaluate_and_record(
            query_type="aggregate_diagnosis",
            base_target=clean_code,
            params=criteria,
            refinement_keys=ref_keys,
            raw_count=raw_count,
        )
        return self._to_result("aggregate_diagnosis", criteria, protected, decision)

    def count_by_medication(
        self,
        *,
        generic_name: str,
        gender: Optional[str] = None,
        state: Optional[str] = None,
    ) -> AggregateQueryResult:
        """Count distinct secure patients with a verified medication active ingredient."""
        clean_med = validate_medication_name(generic_name)
        clean_gender = validate_gender(gender)
        clean_state = validate_state(state)
        ref_keys = enforce_refinement_limit(clean_gender, clean_state)

        where_clauses = [
            "m.medication_mapping_status IN ('mapped_rxnorm', 'mapped_parsed')",
            "(LOWER(COALESCE(m.normalized_generic_name, '')) = ? "
            "OR list_contains(string_split(LOWER(COALESCE(m.normalized_ingredients, '')), '|'), ?))",
        ]
        params: list[Any] = [clean_med, clean_med]
        if clean_gender:
            where_clauses.append("p.GENDER = ?")
            params.append(clean_gender)
        if clean_state:
            where_clauses.append("LOWER(p.STATE) = LOWER(?)")
            params.append(clean_state)

        sql = f"""
            SELECT COUNT(DISTINCT m.patient_id)
            FROM secure_medications m
            JOIN secure_patients p ON m.patient_id = p.patient_id
            WHERE {' AND '.join(where_clauses)}
        """
        with self.duckdb_manager.thread_lock():
            conn = self.duckdb_manager.connect_read_only()
            try:
                raw_count = int(conn.execute(sql, params).fetchone()[0])
            finally:
                conn.close()

        criteria = {"generic_name": clean_med, "gender": clean_gender, "state": clean_state}
        protected, decision = self.ledger.evaluate_and_record(
            query_type="aggregate_medication",
            base_target=clean_med,
            params=criteria,
            refinement_keys=ref_keys,
            raw_count=raw_count,
        )
        return self._to_result("aggregate_medication", criteria, protected, decision)

    def count_by_lab(
        self,
        *,
        loinc_code: str,
        operator: Optional[str] = None,
        value: Optional[float] = None,
        gender: Optional[str] = None,
        state: Optional[str] = None,
    ) -> AggregateQueryResult:
        """Count distinct secure patients matching a LOINC observation and optional numeric threshold."""
        clean_code = validate_code(loinc_code, "loinc_code")
        clean_op = validate_operator(operator)
        if (clean_op is None) != (value is None):
            raise ValueError("Both 'operator' and 'value' must be provided together.")
        clean_gender = validate_gender(gender)
        clean_state = validate_state(state)
        ref_keys = enforce_refinement_limit(clean_gender, clean_state)

        where_clauses = ["o.CODE = ?"]
        params: list[Any] = [clean_code]
        if clean_op is not None and value is not None:
            sql_op = ALLOWED_OPERATORS[clean_op]
            where_clauses.append(
                f"o.normalized_numeric_value IS NOT NULL AND o.normalized_numeric_value {sql_op} ?"
            )
            params.append(float(value))
            ref_keys = ref_keys + ["lab_threshold"]
        if clean_gender:
            where_clauses.append("p.GENDER = ?")
            params.append(clean_gender)
        if clean_state:
            where_clauses.append("LOWER(p.STATE) = LOWER(?)")
            params.append(clean_state)

        sql = f"""
            SELECT COUNT(DISTINCT o.patient_id)
            FROM secure_observations o
            JOIN secure_patients p ON o.patient_id = p.patient_id
            WHERE {' AND '.join(where_clauses)}
        """
        with self.duckdb_manager.thread_lock():
            conn = self.duckdb_manager.connect_read_only()
            try:
                raw_count = int(conn.execute(sql, params).fetchone()[0])
            finally:
                conn.close()

        criteria = {
            "loinc_code": clean_code,
            "operator": clean_op,
            "value": value,
            "gender": clean_gender,
            "state": clean_state,
        }
        protected, decision = self.ledger.evaluate_and_record(
            query_type="aggregate_lab",
            base_target=clean_code,
            params=criteria,
            refinement_keys=ref_keys,
            raw_count=raw_count,
        )
        return self._to_result("aggregate_lab", criteria, protected, decision)

    @staticmethod
    def _to_result(
        query_type: str,
        criteria: Dict[str, Any],
        protected: ProtectedCount,
        decision: str,
    ) -> AggregateQueryResult:
        return AggregateQueryResult(
            query_type=query_type,
            criteria=criteria,
            patient_count=protected.count,
            suppressed=protected.suppressed,
            suppression_reason=protected.suppression_reason,
            disclosure_decision=decision,
            minimum_threshold=protected.minimum_threshold,
        )

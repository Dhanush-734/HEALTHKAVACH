"""Post-transformation privacy and research-invariance verification checks."""

from typing import Any, Dict
import duckdb


def verify_privacy_transformation(conn: duckdb.DuckDBPyConnection) -> Dict[str, Any]:
    """Verify row-count parity, age cap <= 90, and research question invariance."""
    parity: Dict[str, bool] = {}
    for tbl in ("patients", "conditions", "medications", "observations"):
        norm_cnt = conn.execute(f"SELECT COUNT(*) FROM norm_{tbl}").fetchone()[0]
        sec_cnt = conn.execute(f"SELECT COUNT(*) FROM secure_{tbl}").fetchone()[0]
        parity[tbl] = norm_cnt == sec_cnt

    max_age_row = conn.execute(
        "SELECT MAX(age_at_first_metformin) FROM secure_patients"
    ).fetchone()
    max_age = max_age_row[0] if max_age_row else None
    age_cap_ok = max_age is None or max_age <= 90

    # Independent research question invariance check:
    # Patients aged >= 18 at first metformin, with Diabetes (44054006),
    # and >= 1 HbA1c (4548-4) > 5.7% on a later calendar day than first metformin date.
    norm_answer = conn.execute(
        """
        WITH first_met AS (
            SELECT PATIENT AS pid, MIN(START) AS first_met_date
            FROM norm_medications
            WHERE normalized_generic_name = 'metformin'
               OR LOWER(COALESCE(normalized_ingredients, '')) LIKE '%metformin%'
            GROUP BY PATIENT
        ),
        eligible AS (
            SELECT
                p.Id AS pid,
                fm.first_met_date,
                CAST(DATE_DIFF('year', CAST(p.BIRTHDATE AS DATE), CAST(fm.first_met_date AS DATE))
                     - CASE WHEN (MONTH(CAST(fm.first_met_date AS DATE)), DAY(CAST(fm.first_met_date AS DATE)))
                               < (MONTH(CAST(p.BIRTHDATE AS DATE)), DAY(CAST(p.BIRTHDATE AS DATE)))
                            THEN 1 ELSE 0 END AS INTEGER) AS age_at_met
            FROM norm_patients p
            JOIN first_met fm ON p.Id = fm.pid
            WHERE p.BIRTHDATE IS NOT NULL AND p.BIRTHDATE <> ''
        ),
        diab AS (
            SELECT DISTINCT PATIENT AS pid
            FROM norm_conditions
            WHERE CODE = '44054006'
        ),
        hba1c AS (
            SELECT PATIENT AS pid, DATE AS obs_date, normalized_numeric_value AS val
            FROM norm_observations
            WHERE CODE = '4548-4' AND canonical_unit = '%' AND normalized_numeric_value > 5.7
        )
        SELECT COUNT(DISTINCT e.pid)
        FROM eligible e
        JOIN diab d ON e.pid = d.pid
        JOIN hba1c h ON e.pid = h.pid
        WHERE e.age_at_met >= 18
          AND CAST(h.obs_date AS DATE) > CAST(e.first_met_date AS DATE)
        """
    ).fetchone()[0]

    secure_answer = conn.execute(
        """
        WITH first_met AS (
            SELECT patient_id, MIN(START) AS first_met_date
            FROM secure_medications
            WHERE normalized_generic_name = 'metformin'
               OR LOWER(COALESCE(normalized_ingredients, '')) LIKE '%metformin%'
            GROUP BY patient_id
        ),
        diab AS (
            SELECT DISTINCT patient_id
            FROM secure_conditions
            WHERE CODE = '44054006'
        ),
        hba1c AS (
            SELECT patient_id, DATE AS obs_date
            FROM secure_observations
            WHERE CODE = '4548-4' AND canonical_unit = '%' AND normalized_numeric_value > 5.7
        )
        SELECT COUNT(DISTINCT p.patient_id)
        FROM secure_patients p
        JOIN first_met fm ON p.patient_id = fm.patient_id
        JOIN diab d ON p.patient_id = d.patient_id
        JOIN hba1c h ON p.patient_id = h.patient_id
        WHERE p.age_at_first_metformin >= 18
          AND CAST(h.obs_date AS DATE) > CAST(fm.first_met_date AS DATE)
        """
    ).fetchone()[0]

    return {
        "row_count_parity": parity,
        "all_tables_match_norm_counts": all(parity.values()),
        "age_cap_enforced": age_cap_ok,
        "research_answer_invariance": norm_answer == secure_answer,
    }

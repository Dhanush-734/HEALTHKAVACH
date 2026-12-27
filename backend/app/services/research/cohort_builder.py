"""Internal aggregate cohort builder operating strictly on secure_* DuckDB tables."""

from dataclasses import dataclass
import duckdb

from app.services.research.diagnosis_matcher import T2D_DIAGNOSIS_CTE
from app.services.research.metformin_detector import EARLIEST_METFORMIN_CTE

HBA1C_LOINC_CODE = "4548-4"
HBA1C_THRESHOLD_PCT = 5.7


@dataclass(frozen=True)
class RawCohortCounts:
    """Internal-only aggregate counts before DisclosureGuard suppression."""

    total_secure_patients: int
    t2d_diagnosed_patients: int
    verified_metformin_patients: int
    t2d_and_metformin_patients: int
    age_18_plus_eligible_patients: int
    excluded_missing_age_or_metformin: int
    excluded_under_18: int
    final_qualifying_patients: int


def compute_challenge_cohort_counts(conn: duckdb.DuckDBPyConnection) -> RawCohortCounts:
    """Compute exact aggregate stage counts from secure_* tables."""
    total_patients = int(
        conn.execute("SELECT COUNT(DISTINCT patient_id) FROM secure_patients").fetchone()[0]
    )

    t2d_count = int(
        conn.execute(
            f"WITH {T2D_DIAGNOSIS_CTE} SELECT COUNT(*) FROM t2d_patients"
        ).fetchone()[0]
    )

    met_count = int(
        conn.execute(
            f"WITH {EARLIEST_METFORMIN_CTE} SELECT COUNT(*) FROM first_metformin"
        ).fetchone()[0]
    )

    t2d_and_met_count = int(
        conn.execute(
            f"""
            WITH {T2D_DIAGNOSIS_CTE},
                 {EARLIEST_METFORMIN_CTE}
            SELECT COUNT(*)
            FROM t2d_patients d
            JOIN first_metformin fm ON d.patient_id = fm.patient_id
            """
        ).fetchone()[0]
    )

    age_18_plus_count = int(
        conn.execute(
            f"""
            WITH {T2D_DIAGNOSIS_CTE},
                 {EARLIEST_METFORMIN_CTE}
            SELECT COUNT(*)
            FROM secure_patients p
            JOIN t2d_patients d ON p.patient_id = d.patient_id
            JOIN first_metformin fm ON p.patient_id = fm.patient_id
            WHERE p.age_at_first_metformin IS NOT NULL
              AND p.age_at_first_metformin >= 18
            """
        ).fetchone()[0]
    )

    excluded_under_18 = int(
        conn.execute(
            f"""
            WITH {T2D_DIAGNOSIS_CTE},
                 {EARLIEST_METFORMIN_CTE}
            SELECT COUNT(*)
            FROM secure_patients p
            JOIN t2d_patients d ON p.patient_id = d.patient_id
            JOIN first_metformin fm ON p.patient_id = fm.patient_id
            WHERE p.age_at_first_metformin IS NOT NULL
              AND p.age_at_first_metformin < 18
            """
        ).fetchone()[0]
    )

    excluded_missing_age = t2d_and_met_count - age_18_plus_count - excluded_under_18

    final_count = int(
        conn.execute(
            f"""
            WITH {T2D_DIAGNOSIS_CTE},
                 {EARLIEST_METFORMIN_CTE},
                 qualifying_hba1c AS (
                     SELECT DISTINCT o.patient_id
                     FROM secure_observations o
                     JOIN first_metformin fm ON o.patient_id = fm.patient_id
                     WHERE o.CODE = '{HBA1C_LOINC_CODE}'
                       AND o.canonical_unit = '%'
                       AND o.normalized_numeric_value IS NOT NULL
                       AND o.normalized_numeric_value > {HBA1C_THRESHOLD_PCT}
                       AND o.DATE IS NOT NULL
                       AND o.DATE <> ''
                       AND CAST(o.DATE AS DATE) > CAST(fm.first_metformin_date AS DATE)
                 )
            SELECT COUNT(DISTINCT p.patient_id)
            FROM secure_patients p
            JOIN t2d_patients d ON p.patient_id = d.patient_id
            JOIN first_metformin fm ON p.patient_id = fm.patient_id
            JOIN qualifying_hba1c h ON p.patient_id = h.patient_id
            WHERE p.age_at_first_metformin IS NOT NULL
              AND p.age_at_first_metformin >= 18
            """
        ).fetchone()[0]
    )

    return RawCohortCounts(
        total_secure_patients=total_patients,
        t2d_diagnosed_patients=t2d_count,
        verified_metformin_patients=met_count,
        t2d_and_metformin_patients=t2d_and_met_count,
        age_18_plus_eligible_patients=age_18_plus_count,
        excluded_missing_age_or_metformin=excluded_missing_age,
        excluded_under_18=excluded_under_18,
        final_qualifying_patients=final_count,
    )

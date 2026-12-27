"""Human-readable methodological explanation for the Hackathon challenge query."""

from typing import Any, Dict

RESEARCH_QUESTION = (
    "How many patients aged 18 or over when they started metformin, with type 2 diabetes, "
    "had at least one HbA1c above 5.7% after their first metformin date?"
)

RESEARCH_QUERY_VERSION = "1.0.0"


def build_challenge_explanation(min_cohort_threshold: int = 10) -> Dict[str, Any]:
    """Return structured, non-PII explanation of all clinical inclusion and privacy rules."""
    return {
        "research_question": RESEARCH_QUESTION,
        "query_version": RESEARCH_QUERY_VERSION,
        "rules": {
            "type_2_diabetes_diagnosis": (
                "Includes distinct patients with at least one condition record in secure_conditions "
                "where CODE = '44054006' and DESCRIPTION = 'Diabetes' on any calendar date "
                "(before, on, or after metformin initiation)."
            ),
            "first_metformin_date": (
                "Identifies all verified medication records (medication_mapping_status in "
                "['mapped_rxnorm', 'mapped_parsed']) where 'metformin' is the normalized generic name "
                "or an active ingredient in a verified combination medication. Unresolved medications "
                "are excluded. Uses the earliest START calendar date per pseudonymized patient."
            ),
            "age_requirement": (
                "Uses age_at_first_metformin computed in Phase 3 from the original unshifted BIRTHDATE "
                "and earliest metformin START date (accounting for whether the birthday occurred in that year). "
                "Requires age >= 18. The 90-year upper cap does not affect the >= 18 eligibility check. "
                "Patients with missing age or missing metformin start date are excluded."
            ),
            "hba1c_requirement": (
                "Includes observations in secure_observations with LOINC CODE = '4548-4', normalized "
                "canonical_unit = '%', and normalized_numeric_value > 5.7 (strictly greater than 5.7%). "
                "Requires CAST(DATE AS DATE) > CAST(first_metformin_date AS DATE)."
            ),
            "same_day_exclusion": (
                "HbA1c measurements taken on the same calendar day as the first metformin START date "
                "do NOT qualify because the rule requires an observation on a strictly later day."
            ),
            "distinct_patient_counting": (
                "Counts each eligible pseudonymized patient_id exactly once regardless of how many "
                "qualifying HbA1c observations, metformin prescriptions, or diabetes rows they have."
            ),
            "minimum_cohort_suppression": (
                f"Applies a minimum cohort threshold of {min_cohort_threshold} patients to the final "
                "answer, every stage metric, and all aggregate endpoints. Any count below the threshold "
                "is suppressed and replaced with a generic privacy notice."
            ),
        },
        "data_sources": [
            "secure_patients",
            "secure_conditions",
            "secure_medications",
            "secure_observations",
        ],
    }

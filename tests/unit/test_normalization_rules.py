"""Unit tests for Phase 2 normalization rules (dates, duplicates, meds, units, missing values)."""

from app.services.normalization.date_normalizer import normalize_date_to_yyyy_mm_dd
from app.services.normalization.duplicate_detector import ExactDuplicateDetector
from app.services.normalization.lab_unit_normalizer import normalize_observation_unit
from app.services.normalization.medication_normalizer import normalize_medication
from app.services.normalization.missing_value_handler import (
    interpret_observation_unit,
    interpret_stop_date,
)


def test_calendar_date_and_timestamp_extraction_without_tz_conversion() -> None:
    res1 = normalize_date_to_yyyy_mm_dd("2021-07-04", allow_blank=False)
    assert res1.is_valid is True
    assert res1.normalized_value == "2021-07-04"
    assert res1.was_transformed is False

    # Late-night UTC timestamp must keep calendar date 2021-07-04 (no TZ shift)
    res2 = normalize_date_to_yyyy_mm_dd("2021-07-04T23:55:00Z", allow_blank=False)
    assert res2.is_valid is True
    assert res2.normalized_value == "2021-07-04"
    assert res2.was_transformed is True


def test_invalid_date_rejection() -> None:
    bad = normalize_date_to_yyyy_mm_dd("2021-02-29", allow_blank=False)
    assert bad.is_valid is False
    assert bad.normalized_value is None


def test_exact_duplicate_removal_and_preservation_of_non_identical() -> None:
    det = ExactDuplicateDetector()
    row_a = ("2021-01-01", "P1", "E1", "4548-4", "HbA1c", "6.5", "%", "numeric")
    row_a_dup = ("2021-01-01", "P1", "E1", "4548-4", "HbA1c", "6.5", "%", "numeric")
    # Same patient, date, code — different value (legitimate repeated observation)
    row_b = ("2021-01-01", "P1", "E1", "4548-4", "HbA1c", "6.8", "%", "numeric")

    assert det.check_and_register(row_a) is False
    assert det.check_and_register(row_a_dup) is True
    assert det.check_and_register(row_b) is False
    assert det.duplicates_removed == 1


def test_blank_stop_and_missing_optional_fields() -> None:
    ongoing = interpret_stop_date(None)
    assert ongoing.status == "ongoing"
    assert ongoing.normalized_value is None

    completed = interpret_stop_date("2022-01-15")
    assert completed.status == "completed"
    assert completed.normalized_value == "2022-01-15"

    text_unit = interpret_observation_unit("text", "")
    assert text_unit.status == "not_applicable"


def test_medication_generic_combination_and_unresolved() -> None:
    met = normalize_medication(
        "860975",
        "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
    )
    assert met.mapping_status == "mapped_rxnorm"
    assert met.normalized_generic_name == "metformin"
    assert met.is_combination is False

    combo = normalize_medication(
        "562251",
        "Amoxicillin 250 MG / Clavulanate 125 MG Oral Tablet",
    )
    assert combo.mapping_status == "mapped_rxnorm"
    assert combo.is_combination is True
    assert combo.ingredients == ("amoxicillin", "clavulanate")

    unresolved = normalize_medication("BAD-CODE", "Mystery Compound")
    assert unresolved.mapping_status == "unresolved"
    assert unresolved.normalized_generic_name is None
    assert unresolved.unresolved_reason is not None


def test_hba1c_unit_preservation_conversion_and_unrelated_loinc() -> None:
    # 1. HbA1c % preserved
    pct = normalize_observation_unit("4548-4", "6.5", "%", "numeric")
    assert pct.is_valid is True
    assert pct.canonical_unit == "%"
    assert pct.normalized_numeric_value == 6.5
    assert pct.was_converted is False

    # 2. HbA1c mmol/mol converted: 0.09148 * 48 + 2.152 = 6.54304
    mmol = normalize_observation_unit("4548-4", "48", "mmol/mol", "numeric")
    assert mmol.is_valid is True
    assert mmol.canonical_unit == "%"
    assert mmol.was_converted is True
    assert abs(mmol.normalized_numeric_value - 6.54304) < 1e-6

    # 3. Unknown/incompatible unit rejected
    bad_unit = normalize_observation_unit("4548-4", "6.5", "mg/dL", "numeric")
    assert bad_unit.is_valid is False
    assert bad_unit.unit_status == "rejected_unknown_unit"

    # 4. Unrelated LOINC code (Glucose 2339-0) does NOT get HbA1c conversion
    glucose = normalize_observation_unit("2339-0", "95.0", "mg/dL", "numeric")
    assert glucose.is_valid is True
    assert glucose.canonical_unit == "mg/dL"
    assert glucose.normalized_numeric_value == 95.0
    assert glucose.was_converted is False

    glucose_bad = normalize_observation_unit("2339-0", "5.3", "mmol/mol", "numeric")
    assert glucose_bad.is_valid is False

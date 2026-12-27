"""Unit tests for Phase 4 disclosure guard, query ledger, and parameter validation."""

from pathlib import Path
import pytest

from app.services.research.disclosure_guard import DisclosureGuard
from app.services.research.query_ledger import QueryLedger
from app.services.research.query_validator import (
    enforce_refinement_limit,
    validate_code,
    validate_gender,
    validate_medication_name,
    validate_operator,
)


def test_disclosure_guard_threshold_9_vs_10() -> None:
    guard = DisclosureGuard(min_threshold=10)

    suppressed = guard.protect_count(9)
    assert suppressed.suppressed is True
    assert suppressed.count is None
    assert suppressed.suppression_reason is not None

    permitted = guard.protect_count(10)
    assert permitted.suppressed is False
    assert permitted.count == 10
    assert permitted.suppression_reason is None


def test_query_ledger_blocks_differencing_subtraction(tmp_path: Path) -> None:
    ledger = QueryLedger(tmp_path / "ledger.json", min_threshold=10)

    # 1. Unrefined query returns 25 -> permitted
    res1, dec1 = ledger.evaluate_and_record(
        query_type="aggregate_diagnosis",
        base_target="44054006",
        params={"code": "44054006", "gender": None},
        refinement_keys=[],
        raw_count=25,
    )
    assert dec1 == "permitted"
    assert res1.count == 25

    # 2. Refined query returns 20 -> delta = 5 (< 10), which would reveal a 5-patient subgroup!
    res2, dec2 = ledger.evaluate_and_record(
        query_type="aggregate_diagnosis",
        base_target="44054006",
        params={"code": "44054006", "gender": "M"},
        refinement_keys=["gender"],
        raw_count=20,
    )
    assert dec2 == "suppressed_differencing"
    assert res2.suppressed is True
    assert res2.count is None


def test_query_validator_rejects_sql_injection_and_invalid_inputs() -> None:
    assert validate_code("44054006") == "44054006"
    assert validate_medication_name("metformin") == "metformin"
    assert validate_operator("gt") == "gt"
    assert validate_gender("f") == "F"

    with pytest.raises(ValueError):
        validate_code("44054006; DROP TABLE secure_patients;")
    with pytest.raises(ValueError):
        validate_code("44054006 UNION SELECT * FROM secure_patients")
    with pytest.raises(ValueError):
        validate_operator("invalid_op")
    with pytest.raises(ValueError):
        enforce_refinement_limit("M", "Massachusetts")

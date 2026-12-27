"""Unit tests for Phase 3 HMAC pseudonymization, age calculation, date shifting, and secret redaction."""

from datetime import datetime
import logging

import pytest

from app.core.logging import SensitiveDataRedactionFilter
from app.services.privacy.age_calculator import calculate_age_at_date
from app.services.privacy.date_shift import PatientDateShifter
from app.services.privacy.hmac_identity import HmacPseudonymizer, resolve_hmac_secret


def test_hmac_determinism_and_secret_sensitivity() -> None:
    p1 = HmacPseudonymizer("test-secret-key-alpha-123456")
    p2 = HmacPseudonymizer("test-secret-key-alpha-123456")
    p_other = HmacPseudonymizer("test-secret-key-beta-654321")

    assert p1.pseudonymize("PATIENT-123", "patient") == p2.pseudonymize("PATIENT-123", "patient")
    assert p1.pseudonymize("PATIENT-123", "patient") != p_other.pseudonymize("PATIENT-123", "patient")
    # Domain separation: same ID across different domains must differ
    assert p1.pseudonymize("ID-999", "patient") != p1.pseudonymize("ID-999", "encounter")


def test_resolve_hmac_secret_rejects_placeholder_or_missing(monkeypatch) -> None:
    monkeypatch.delenv("CLINIQ_HMAC_SECRET", raising=False)
    with pytest.raises(ValueError):
        resolve_hmac_secret()
    with pytest.raises(ValueError):
        resolve_hmac_secret("CHANGE_ME_PLACEHOLDER")


def test_age_calculation_before_after_birthday_cap_and_missing() -> None:
    # Before birthday in 2021 (born 1980-08-20, metformin 2021-03-10 -> 40)
    before = calculate_age_at_date("1980-08-20", "2021-03-10")
    assert before.status == "calculated"
    assert before.age == 40
    assert before.is_capped_at_90 is False

    # After birthday in 2021 (born 1980-03-10, metformin 2021-08-20 -> 41)
    after = calculate_age_at_date("1980-03-10", "2021-08-20")
    assert after.status == "calculated"
    assert after.age == 41
    assert after.is_capped_at_90 is False

    # Age capped at 90 (born 1920-01-01, metformin 2021-05-01 -> 101 -> 90)
    capped = calculate_age_at_date("1920-01-01", "2021-05-01")
    assert capped.status == "calculated"
    assert capped.age == 90
    assert capped.is_capped_at_90 is True

    # Missing birth date
    missing = calculate_age_at_date("", "2021-05-01")
    assert missing.status == "missing_birthdate"
    assert missing.age is None


def test_patient_level_date_shifting_preserves_order_and_same_day() -> None:
    shifter = PatientDateShifter("test-secret-key-alpha-123456")
    d1 = shifter.shift_date("PAT-A", "2021-03-10")
    d2_same = shifter.shift_date("PAT-A", "2021-03-10")
    d3_later = shifter.shift_date("PAT-A", "2021-03-15")

    assert d1 == d2_same
    assert d1 != "2021-03-10"
    dt1 = datetime.strptime(d1, "%Y-%m-%d").date()
    dt3 = datetime.strptime(d3_later, "%Y-%m-%d").date()
    assert (dt3 - dt1).days == 5


def test_secret_redaction_in_logs() -> None:
    log_filter = SensitiveDataRedactionFilter()
    record = logging.LogRecord(
        name="cliniq.privacy",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Config CLINIQ_HMAC_SECRET=super-secret-value-123456",
        args=(),
        exc_info=None,
    )
    assert log_filter.filter(record) is True
    assert "super-secret-value-123456" not in record.msg

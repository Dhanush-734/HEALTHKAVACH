"""True calendar age calculation at first metformin exposure with 90-year cap."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

AGE_CAP_YEARS = 90


@dataclass(frozen=True)
class AgeCalculationResult:
    """Derived age result before birth date removal."""

    age: Optional[int]
    is_capped_at_90: bool
    status: str  # "calculated" | "missing_birthdate" | "invalid_birthdate" | "no_metformin_exposure" | "invalid_reference_date"


def calculate_age_at_date(
    birthdate_str: Optional[str],
    reference_date_str: Optional[str],
) -> AgeCalculationResult:
    """Calculate true calendar age at reference_date_str, capped at 90.

    Accounts for whether the birthday has occurred in the reference year.
    Must always be called with original (unshifted) calendar dates.
    """
    if birthdate_str is None or not birthdate_str.strip():
        return AgeCalculationResult(
            age=None,
            is_capped_at_90=False,
            status="missing_birthdate",
        )

    if reference_date_str is None or not reference_date_str.strip():
        return AgeCalculationResult(
            age=None,
            is_capped_at_90=False,
            status="no_metformin_exposure",
        )

    try:
        birth = datetime.strptime(birthdate_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        return AgeCalculationResult(
            age=None,
            is_capped_at_90=False,
            status="invalid_birthdate",
        )

    try:
        ref = datetime.strptime(reference_date_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        return AgeCalculationResult(
            age=None,
            is_capped_at_90=False,
            status="invalid_reference_date",
        )

    raw_age = ref.year - birth.year - ((ref.month, ref.day) < (birth.month, birth.day))
    if raw_age < 0:
        return AgeCalculationResult(
            age=None,
            is_capped_at_90=False,
            status="invalid_birthdate",
        )

    capped = raw_age > AGE_CAP_YEARS
    return AgeCalculationResult(
        age=min(raw_age, AGE_CAP_YEARS),
        is_capped_at_90=capped,
        status="calculated",
    )

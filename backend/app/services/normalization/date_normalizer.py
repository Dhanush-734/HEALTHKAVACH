"""Calendar date normalization to YYYY-MM-DD without timezone conversion."""

from dataclasses import dataclass
from datetime import date, datetime
import re
from typing import Optional

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATETIME_Z_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_DATETIME_NO_Z_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")

DATE_NORMALIZATION_VERSION = "1.0.0"
MIN_VALID_YEAR = 1850
MAX_VALID_YEAR = 2100


@dataclass(frozen=True)
class DateNormalizationResult:
    """Outcome of normalizing a single date/timestamp field."""

    normalized_value: Optional[str]
    is_valid: bool
    was_transformed: bool
    is_blank: bool
    reason: Optional[str] = None


def normalize_date_to_yyyy_mm_dd(
    value: Optional[str],
    *,
    allow_blank: bool = True,
) -> DateNormalizationResult:
    """Normalize YYYY-MM-DD or ISO-8601 timestamp to calendar YYYY-MM-DD.

    Extracts the calendar date literal written in the source string without
    converting between timezones or shifting dates.
    """
    if value is None or value.strip() == "":
        if allow_blank:
            return DateNormalizationResult(
                normalized_value=None,
                is_valid=True,
                was_transformed=False,
                is_blank=True,
            )
        return DateNormalizationResult(
            normalized_value=None,
            is_valid=False,
            was_transformed=False,
            is_blank=True,
            reason="Required date value is blank.",
        )

    raw = value.strip()
    parsed: date
    was_transformed = False

    try:
        if _DATE_RE.match(raw):
            parsed = datetime.strptime(raw, "%Y-%m-%d").date()
        elif _DATETIME_Z_RE.match(raw):
            parsed = datetime.strptime(raw, "%Y-%m-%dT%H:%M:%SZ").date()
            was_transformed = True
        elif _DATETIME_NO_Z_RE.match(raw):
            parsed = datetime.strptime(raw, "%Y-%m-%dT%H:%M:%S").date()
            was_transformed = True
        else:
            return DateNormalizationResult(
                normalized_value=None,
                is_valid=False,
                was_transformed=False,
                is_blank=False,
                reason="Unrecognized date or timestamp format.",
            )
    except ValueError:
        return DateNormalizationResult(
            normalized_value=None,
            is_valid=False,
            was_transformed=False,
            is_blank=False,
            reason="Impossible calendar date.",
        )

    if not (MIN_VALID_YEAR <= parsed.year <= MAX_VALID_YEAR):
        return DateNormalizationResult(
            normalized_value=None,
            is_valid=False,
            was_transformed=False,
            is_blank=False,
            reason=f"Date year outside allowed range [{MIN_VALID_YEAR}, {MAX_VALID_YEAR}].",
        )

    return DateNormalizationResult(
        normalized_value=parsed.strftime("%Y-%m-%d"),
        is_valid=True,
        was_transformed=was_transformed,
        is_blank=False,
    )

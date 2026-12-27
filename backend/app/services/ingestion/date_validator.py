"""Strict date and timestamp validation preserving original source values."""

from datetime import date, datetime
import re
from typing import Optional

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATETIME_Z_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_DATETIME_NO_Z_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")

MIN_VALID_YEAR = 1850
MAX_VALID_YEAR = 2100


def is_valid_clinical_date(value: Optional[str], allow_blank: bool = True) -> bool:
    """Validate date or ISO-8601 timestamp without timezone conversion or mutation.

    Accepted formats:
    - YYYY-MM-DD
    - YYYY-MM-DDTHH:MM:SSZ
    - YYYY-MM-DDTHH:MM:SS
    """
    if value is None:
        return allow_blank

    stripped = value.strip()
    if stripped == "":
        return allow_blank

    parsed_date: date
    try:
        if _DATE_RE.match(stripped):
            parsed_date = datetime.strptime(stripped, "%Y-%m-%d").date()
        elif _DATETIME_Z_RE.match(stripped):
            parsed_date = datetime.strptime(stripped, "%Y-%m-%dT%H:%M:%SZ").date()
        elif _DATETIME_NO_Z_RE.match(stripped):
            parsed_date = datetime.strptime(stripped, "%Y-%m-%dT%H:%M:%S").date()
        else:
            return False
    except ValueError:
        return False

    return MIN_VALID_YEAR <= parsed_date.year <= MAX_VALID_YEAR

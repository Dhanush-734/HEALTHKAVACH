"""Allowlisted parameter validation for privacy-safe aggregate queries."""

import re
from typing import Dict, Optional

_CODE_RE = re.compile(r"^[A-Za-z0-9_.-]{1,32}$")
_MED_NAME_RE = re.compile(r"^[a-z0-9 /_-]{1,80}$")
_SQL_INJECTION_RE = re.compile(
    r"(?i)(;|--|\bSELECT\b|\bUNION\b|\bDROP\b|\bDELETE\b|\bINSERT\b|\bUPDATE\b|\bOR\s+1=1\b)"
)

ALLOWED_OPERATORS: Dict[str, str] = {
    "gt": ">",
    "gte": ">=",
    "lt": "<",
    "lte": "<=",
    "eq": "=",
}

ALLOWED_GENDERS = {"M", "F"}


def _reject_if_unsafe(value: str, field_name: str) -> None:
    if _SQL_INJECTION_RE.search(value):
        raise ValueError(f"Unsupported or unsafe characters in '{field_name}'.")


def validate_code(value: str, field_name: str = "code") -> str:
    """Validate SNOMED or LOINC code against strict allowlist pattern."""
    cleaned = value.strip()
    _reject_if_unsafe(cleaned, field_name)
    if not _CODE_RE.match(cleaned):
        raise ValueError(f"Invalid {field_name} format.")
    return cleaned


def validate_medication_name(value: str) -> str:
    """Validate generic medication name filter."""
    cleaned = value.strip().lower()
    _reject_if_unsafe(cleaned, "generic_name")
    if not _MED_NAME_RE.match(cleaned):
        raise ValueError("Invalid generic_name format.")
    return cleaned


def validate_operator(op: Optional[str]) -> Optional[str]:
    """Validate comparison operator against allowlist."""
    if op is None:
        return None
    cleaned = op.strip().lower()
    if cleaned not in ALLOWED_OPERATORS:
        raise ValueError(f"Unsupported operator. Allowed: {', '.join(sorted(ALLOWED_OPERATORS))}.")
    return cleaned


def validate_gender(gender: Optional[str]) -> Optional[str]:
    """Validate optional gender filter."""
    if gender is None or not gender.strip():
        return None
    cleaned = gender.strip().upper()
    if cleaned not in ALLOWED_GENDERS:
        raise ValueError("Unsupported gender filter. Allowed: M, F.")
    return cleaned


def validate_state(state: Optional[str]) -> Optional[str]:
    """Validate optional state filter."""
    if state is None or not state.strip():
        return None
    cleaned = state.strip()
    _reject_if_unsafe(cleaned, "state")
    if not re.match(r"^[A-Za-z ]{2,40}$", cleaned):
        raise ValueError("Invalid state filter format.")
    return cleaned


def enforce_refinement_limit(gender: Optional[str], state: Optional[str]) -> list[str]:
    """Restrict demographic refinements to at most 1 dimension to prevent cohort narrowing."""
    active: list[str] = []
    if gender:
        active.append("gender")
    if state:
        active.append("state")
    if len(active) > 1:
        raise ValueError(
            "Combining multiple demographic refinement filters in a single aggregate query "
            "is blocked to prevent cohort narrowing."
        )
    return active

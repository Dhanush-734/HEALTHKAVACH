"""Explicit missing-value policies preserving clinical semantics."""

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Optional


MISSING_VALUE_POLICY_VERSION = "1.0.0"


@dataclass(frozen=True)
class MissingValueOutcome:
    """Categorized missing-value interpretation."""

    status: str  # "present" | "ongoing" | "not_deceased" | "not_applicable" | "missing_optional" | "missing_measurement"
    normalized_value: Optional[str]


class MissingValueTracker:
    """Tracks blank/missing optional fields per dataset and column without inventing values."""

    def __init__(self) -> None:
        self.counts: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))

    def record_blank(self, table_name: str, column_name: str) -> None:
        """Increment blank-field counter for table/column."""
        self.counts[table_name][column_name] += 1

    def to_dict(self) -> Dict[str, Dict[str, int]]:
        """Return plain nested dictionary of missing-value counts."""
        return {tbl: dict(cols) for tbl, cols in self.counts.items()}


def interpret_stop_date(normalized_stop: Optional[str]) -> MissingValueOutcome:
    """Blank STOP date in conditions or medications means ongoing."""
    if normalized_stop is None or normalized_stop == "":
        return MissingValueOutcome(status="ongoing", normalized_value=None)
    return MissingValueOutcome(status="completed", normalized_value=normalized_stop)


def interpret_death_date(normalized_death: Optional[str]) -> MissingValueOutcome:
    """Blank DEATHDATE in patients means no recorded death date."""
    if normalized_death is None or normalized_death == "":
        return MissingValueOutcome(status="none_recorded", normalized_value=None)
    return MissingValueOutcome(status="recorded", normalized_value=normalized_death)


def interpret_observation_unit(
    obs_type: str,
    raw_unit: Optional[str],
) -> MissingValueOutcome:
    """Distinguish not-applicable units on text observations from missing units on numeric ones."""
    cleaned = "" if raw_unit is None else raw_unit.strip()
    if cleaned:
        return MissingValueOutcome(status="present", normalized_value=cleaned)
    if obs_type.strip().lower() == "text":
        return MissingValueOutcome(status="not_applicable", normalized_value=None)
    return MissingValueOutcome(status="missing_unit", normalized_value=None)

"""Minimum-cohort disclosure guard (default threshold = 10 patients)."""

from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional

DEFAULT_MIN_COHORT_THRESHOLD = 10
SUPPRESSION_MESSAGE = (
    "Result suppressed because the cohort size is below the minimum privacy threshold."
)
DIFFERENCING_SUPPRESSION_MESSAGE = (
    "Result suppressed by disclosure control to prevent cohort differencing."
)


@dataclass(frozen=True)
class ProtectedCount:
    """Represents a privacy-guarded aggregate patient count."""

    count: Optional[int]
    suppressed: bool
    suppression_reason: Optional[str]
    minimum_threshold: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DisclosureGuard:
    """Enforces minimum cohort size on every aggregate count and breakdown."""

    def __init__(self, min_threshold: int = DEFAULT_MIN_COHORT_THRESHOLD) -> None:
        if min_threshold < 1:
            raise ValueError("Minimum cohort threshold must be at least 1.")
        self.min_threshold = min_threshold

    def protect_count(self, raw_count: int) -> ProtectedCount:
        """Return exact count if >= min_threshold, else suppress it."""
        if raw_count < self.min_threshold:
            return ProtectedCount(
                count=None,
                suppressed=True,
                suppression_reason=SUPPRESSION_MESSAGE,
                minimum_threshold=self.min_threshold,
            )
        return ProtectedCount(
            count=raw_count,
            suppressed=False,
            suppression_reason=None,
            minimum_threshold=self.min_threshold,
        )

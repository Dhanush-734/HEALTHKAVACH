"""Abstract clinical analytics contract for future phases."""

from abc import ABC, abstractmethod
from typing import Any, Dict


class ClinicalAnalyticsService(ABC):
    """Contract for aggregate cohort queries built atop normalized DuckDB tables."""

    @abstractmethod
    def supported_dimensions(self) -> Dict[str, Any]:
        """Return supported clinical query dimensions without exposing data."""

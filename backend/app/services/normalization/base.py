"""Abstract normalization contract for future phases."""

from abc import ABC, abstractmethod
from typing import Any, Dict


class NormalizationService(ABC):
    """Contract for date standardization, unit harmonization, drug normalization, and deduplication."""

    @abstractmethod
    def describe_rules(self) -> Dict[str, Any]:
        """Return configured normalization rule definitions."""

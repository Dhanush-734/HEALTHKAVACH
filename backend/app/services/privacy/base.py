"""Abstract privacy protection contract for future phases."""

from abc import ABC, abstractmethod
from typing import Dict


class PrivacyService(ABC):
    """Contract for pseudonymization, date shifting, and small-cohort suppression."""

    @abstractmethod
    def get_minimum_cohort_threshold(self) -> int:
        """Return minimum aggregate count allowed in query outputs."""

    @abstractmethod
    def get_policy_metadata(self) -> Dict[str, object]:
        """Return non-sensitive summary of configured privacy parameters."""

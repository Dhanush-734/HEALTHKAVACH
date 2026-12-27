"""Patient reference registry and validation without exposing patient identifiers."""

from typing import Iterable, Set


class PatientRegistry:
    """In-memory set of known patient IDs extracted from accepted patients.csv rows."""

    def __init__(self) -> None:
        self._known_ids: Set[str] = set()

    def register(self, patient_id: str) -> None:
        """Register a valid, non-empty patient identifier."""
        cleaned = patient_id.strip()
        if cleaned:
            self._known_ids.add(cleaned)

    def register_many(self, patient_ids: Iterable[str]) -> None:
        """Register multiple patient identifiers."""
        for pid in patient_ids:
            self.register(pid)

    def is_known(self, patient_id: str) -> bool:
        """Return True if patient_id exists in the accepted patient registry."""
        cleaned = patient_id.strip()
        return bool(cleaned) and cleaned in self._known_ids

    @property
    def count(self) -> int:
        """Return total number of unique registered patient identifiers."""
        return len(self._known_ids)

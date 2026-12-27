"""Deterministic, secret-derived patient-level calendar date shifting."""

from datetime import datetime, timedelta
import hashlib
import hmac
from typing import Dict, Optional

from app.services.privacy.hmac_identity import resolve_hmac_secret

DATE_SHIFT_MAX_DAYS = 365


class PatientDateShifter:
    """Computes one secret HMAC-derived day offset per patient and shifts all their dates identically.

    Algorithm:
    - Computes HMAC-SHA256(key, f"date_shift_v1:{original_patient_id}")
    - Maps first 4 bytes to an integer in [-365, +365], remapping 0 -> +1 so every patient's
      dates are shifted while preserving exact relative chronological order and same-day ties.
    - Offsets are cached in-memory during transformation and never written to DuckDB or reports.
    """

    def __init__(self, secret: str) -> None:
        validated = resolve_hmac_secret(secret)
        self._key = validated.encode("utf-8")
        self._offset_cache: Dict[str, int] = {}

    def _get_offset_days(self, patient_id: str) -> int:
        cached = self._offset_cache.get(patient_id)
        if cached is not None:
            return cached

        digest = hmac.new(
            self._key,
            f"date_shift_v1:{patient_id}".encode("utf-8"),
            hashlib.sha256,
        ).digest()
        span = 2 * DATE_SHIFT_MAX_DAYS
        offset = (int.from_bytes(digest[:4], "big") % span) - DATE_SHIFT_MAX_DAYS
        if offset == 0:
            offset = 1
        self._offset_cache[patient_id] = offset
        return offset

    def shift_date(self, patient_id: str, date_str: Optional[str]) -> Optional[str]:
        """Shift a YYYY-MM-DD calendar date by the patient's secret offset."""
        if date_str is None:
            return None
        cleaned = date_str.strip()
        if not cleaned:
            return None

        parsed = datetime.strptime(cleaned, "%Y-%m-%d").date()
        shifted = parsed + timedelta(days=self._get_offset_days(patient_id))
        return shifted.strftime("%Y-%m-%d")

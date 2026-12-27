"""Deterministic exact-duplicate detector comparing all original source fields."""

import hashlib
from typing import Sequence, Set


DUPLICATE_DETECTION_VERSION = "1.0.0"


class ExactDuplicateDetector:
    """Detects exact duplicate source records using deterministic length-prefixed hashing.

    Only records where every original source column matches an earlier row in the
    same dataset are flagged as duplicates. Legitimate repeated clinical observations
    with differing timestamps, encounters, or values are preserved.
    """

    def __init__(self) -> None:
        self._seen_digests: Set[bytes] = set()
        self.duplicates_removed: int = 0

    @staticmethod
    def _fingerprint(values: Sequence[object]) -> bytes:
        hasher = hashlib.blake2b(digest_size=16)
        for val in values:
            text = "" if val is None else str(val)
            encoded = text.encode("utf-8")
            hasher.update(len(encoded).to_bytes(4, "big"))
            hasher.update(encoded)
        return hasher.digest()

    def check_and_register(self, source_values: Sequence[object]) -> bool:
        """Return True if exact duplicate (and increment counter), else register and return False."""
        digest = self._fingerprint(source_values)
        if digest in self._seen_digests:
            self.duplicates_removed += 1
            return True
        self._seen_digests.add(digest)
        return False

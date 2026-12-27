"""Deterministic HMAC-SHA256 pseudonymization with domain separation."""

import hashlib
import hmac
import os
from typing import Optional

PRIVACY_TRANSFORMATION_VERSION = "1.0.0"

DOMAIN_PREFIXES = {
    "patient": "PAT",
    "encounter": "ENC",
    "payer": "PAY",
}


def resolve_hmac_secret(explicit_secret: Optional[str] = None) -> str:
    """Resolve CLINIQ_HMAC_SECRET from argument or environment; never use a hardcoded fallback."""
    secret = explicit_secret if explicit_secret is not None else os.getenv("CLINIQ_HMAC_SECRET", "")
    cleaned = secret.strip()
    if not cleaned or cleaned.upper().startswith("CHANGE_ME"):
        raise ValueError(
            "CLINIQ_HMAC_SECRET is missing or still set to a placeholder. "
            "Provide a secure secret via environment variable before running Phase 3."
        )
    if len(cleaned) < 16:
        raise ValueError("CLINIQ_HMAC_SECRET must be at least 16 characters.")
    return cleaned


class HmacPseudonymizer:
    """Generates deterministic, domain-separated HMAC-SHA256 pseudonyms."""

    def __init__(self, secret: str) -> None:
        validated = resolve_hmac_secret(secret)
        self._key = validated.encode("utf-8")

    def pseudonymize(self, identifier: Optional[str], domain: str) -> Optional[str]:
        """Return a stable domain-separated pseudonym for identifier, or None if blank."""
        if identifier is None:
            return None
        raw = identifier.strip()
        if not raw:
            return None
        if domain not in DOMAIN_PREFIXES:
            raise ValueError(f"Unsupported pseudonymization domain: {domain}")

        prefix = DOMAIN_PREFIXES[domain]
        message = f"{domain}:{raw}".encode("utf-8")
        digest = hmac.new(self._key, message, hashlib.sha256).hexdigest()
        return f"{prefix}_{digest[:32]}"

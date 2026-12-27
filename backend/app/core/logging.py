"""Structured logging with sensitive-field protection."""

import logging
import re
from typing import Pattern


class SensitiveDataRedactionFilter(logging.Filter):
    """Redacts common PII key-value fragments if accidentally passed to logs."""

    _PATTERNS: tuple[tuple[Pattern[str], str], ...] = (
        (
            re.compile(
                r"(?i)(ssn|passport|drivers|birthdate|address|first|last|patient_id|salt|hmac_secret|cliniq_hmac_secret)"
                r"\s*[:=]\s*['\"]?[^\s,;'\"]+['\"]?"
            ),
            r"\1=[REDACTED]",
        ),
        (
            re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
            "[REDACTED-SSN]",
        ),
    )

    def filter(self, record: logging.LogRecord) -> bool:
        """Sanitize log message text before emission."""
        message = record.getMessage()
        for pattern, replacement in self._PATTERNS:
            message = pattern.sub(replacement, message)
        record.msg = message
        record.args = ()
        return True


def configure_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure application-wide logger with PII redaction filter."""
    logger = logging.getLogger("cliniq")
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%SZ",
        )
        handler.setFormatter(formatter)
        handler.addFilter(SensitiveDataRedactionFilter())
        logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False
    return logger

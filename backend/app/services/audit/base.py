"""Audit event tracking contract (Phase 0 foundation)."""

from dataclasses import dataclass
from datetime import datetime, timezone
import logging
from typing import Optional


@dataclass(frozen=True)
class AuditEvent:
    """Non-sensitive operational audit event."""

    event_type: str
    layer: str
    outcome: str
    timestamp_utc: str
    detail: Optional[str] = None


class AuditLogger:
    """Emits redacted operational audit events to the application logger."""

    def __init__(self) -> None:
        self._logger = logging.getLogger("cliniq.audit")

    def record(self, event_type: str, layer: str, outcome: str, detail: Optional[str] = None) -> AuditEvent:
        """Create and log a non-sensitive operational event."""
        event = AuditEvent(
            event_type=event_type,
            layer=layer,
            outcome=outcome,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            detail=detail,
        )
        self._logger.info(
            "audit_event=%s layer=%s outcome=%s detail=%s",
            event.event_type,
            event.layer,
            event.outcome,
            event.detail or "none",
        )
        return event

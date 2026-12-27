"""Real-time and persisted ingestion progress monitor (non-PII)."""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any, Dict, Literal, Optional

MonitorStatus = Literal["idle", "running", "completed", "failed"]


@dataclass
class IngestionMonitorState:
    """Tracks live or last-known ingestion execution progress."""

    run_id: Optional[str] = None
    current_stage: str = "idle"
    current_file: Optional[str] = None
    total_rows_processed: int = 0
    accepted_rows: int = 0
    rejected_rows: int = 0
    progress_percentage: float = 0.0
    duration_seconds: float = 0.0
    status: MonitorStatus = "idle"
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize monitor state to dictionary."""
        return asdict(self)


class IngestionMonitor:
    """Persists non-sensitive ingestion progress snapshots for API consumption."""

    def __init__(self, status_path: Path) -> None:
        self.status_path = status_path
        self.state = IngestionMonitorState()

    def update(
        self,
        *,
        run_id: Optional[str] = None,
        current_stage: Optional[str] = None,
        current_file: Optional[str] = None,
        total_rows_processed: Optional[int] = None,
        accepted_rows: Optional[int] = None,
        rejected_rows: Optional[int] = None,
        progress_percentage: Optional[float] = None,
        duration_seconds: Optional[float] = None,
        status: Optional[MonitorStatus] = None,
        error_message: Optional[str] = None,
    ) -> None:
        """Update monitor fields and persist atomically."""
        if run_id is not None:
            self.state.run_id = run_id
        if current_stage is not None:
            self.state.current_stage = current_stage
        self.state.current_file = current_file
        if total_rows_processed is not None:
            self.state.total_rows_processed = total_rows_processed
        if accepted_rows is not None:
            self.state.accepted_rows = accepted_rows
        if rejected_rows is not None:
            self.state.rejected_rows = rejected_rows
        if progress_percentage is not None:
            self.state.progress_percentage = round(min(max(progress_percentage, 0.0), 100.0), 2)
        if duration_seconds is not None:
            self.state.duration_seconds = round(duration_seconds, 3)
        if status is not None:
            self.state.status = status
        self.state.error_message = error_message
        self._persist()

    def _persist(self) -> None:
        self.status_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.status_path.with_suffix(".json.tmp")
        temp_path.write_text(json.dumps(self.state.to_dict(), indent=2), encoding="utf-8")
        temp_path.replace(self.status_path)

    @staticmethod
    def load_latest(status_path: Path) -> IngestionMonitorState:
        """Load persisted monitor state or return default idle state."""
        if not status_path.exists() or not status_path.is_file():
            return IngestionMonitorState()
        payload = json.loads(status_path.read_text(encoding="utf-8"))
        return IngestionMonitorState(**payload)

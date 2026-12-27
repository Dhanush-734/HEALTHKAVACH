"""Ingestion accounting models and JSON report persistence (no PII)."""

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional


@dataclass
class FileIngestionMetrics:
    """Exact per-file row accounting."""

    source_file: str
    status: Literal["completed", "failed"] = "completed"
    total_input_rows: int = 0
    accepted_rows: int = 0
    rejected_rows: int = 0
    missing_required_field_count: int = 0
    invalid_date_count: int = 0
    unknown_patient_count: int = 0
    malformed_row_count: int = 0

    def verify_accounting(self) -> None:
        """Enforce INPUT ROWS = ACCEPTED ROWS + REJECTED ROWS and category sum."""
        if self.total_input_rows != self.accepted_rows + self.rejected_rows:
            raise ValueError(
                f"Accounting mismatch for {self.source_file}: "
                f"{self.total_input_rows} != {self.accepted_rows} + {self.rejected_rows}"
            )
        category_sum = (
            self.missing_required_field_count
            + self.invalid_date_count
            + self.unknown_patient_count
            + self.malformed_row_count
        )
        if self.rejected_rows != category_sum:
            raise ValueError(
                f"Rejection category mismatch for {self.source_file}: "
                f"{self.rejected_rows} != {category_sum}"
            )


@dataclass
class IngestionReportData:
    """Aggregate Phase 1 ingestion report (strictly non-PII)."""

    run_id: str
    started_at_utc: str
    finished_at_utc: str
    duration_seconds: float
    status: Literal["completed", "failed"]
    source_files: List[str]
    files: List[FileIngestionMetrics]
    totals: Dict[str, int]
    rejection_categories: Dict[str, int]
    validation_summary: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize report to JSON-compatible dictionary."""
        return {
            "run_id": self.run_id,
            "started_at_utc": self.started_at_utc,
            "finished_at_utc": self.finished_at_utc,
            "duration_seconds": round(self.duration_seconds, 3),
            "status": self.status,
            "source_files": self.source_files,
            "files": [asdict(item) for item in self.files],
            "totals": self.totals,
            "rejection_categories": self.rejection_categories,
            "validation_summary": self.validation_summary,
            "error_message": self.error_message,
        }


def write_ingestion_report(report: IngestionReportData, output_path: Path) -> None:
    """Write ingestion_report.json atomically."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = output_path.with_suffix(".json.tmp")
    temp_path.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
    temp_path.replace(output_path)


def load_ingestion_report(report_path: Path) -> Optional[Dict[str, Any]]:
    """Load persisted ingestion_report.json if present."""
    if not report_path.exists() or not report_path.is_file():
        return None
    return json.loads(report_path.read_text(encoding="utf-8"))

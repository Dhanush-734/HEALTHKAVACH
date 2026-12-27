"""Normalization audit CSV writer and JSON report persistence (strictly non-PII)."""

import csv
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from typing import IO, Any, Dict, List, Literal, Optional


AUDIT_COLUMNS = ("source_file", "source_line_number", "rule_name", "reason")


class NormalizationAuditWriter:
    """Streams safe rule-application/rejection audit metadata to normalization_audit.csv."""

    def __init__(self, output_path: Path) -> None:
        self.output_path = output_path
        self._temp_path = output_path.with_suffix(".csv.tmp")
        self._handle: Optional[IO[str]] = None
        self._writer: Optional[csv.writer] = None
        self.total_written = 0

    def __enter__(self) -> "NormalizationAuditWriter":
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = self._temp_path.open("w", encoding="utf-8", newline="")
        self._writer = csv.writer(self._handle)
        self._writer.writerow(AUDIT_COLUMNS)
        return self

    def record(
        self,
        source_file: str,
        source_line_number: int,
        rule_name: str,
        reason: str,
    ) -> None:
        """Write one non-PII audit row."""
        if self._writer is None:
            raise RuntimeError("NormalizationAuditWriter must be used as a context manager.")
        self._writer.writerow((source_file, source_line_number, rule_name, reason))
        self.total_written += 1

    def commit(self) -> None:
        if self._handle is not None:
            self._handle.flush()
            self._handle.close()
            self._handle = None
            self._writer = None
        if self._temp_path.exists():
            self._temp_path.replace(self.output_path)

    def abort(self) -> None:
        if self._handle is not None:
            self._handle.close()
            self._handle = None
            self._writer = None
        if self._temp_path.exists():
            self._temp_path.unlink()

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type is not None:
            self.abort()
        elif self._handle is not None:
            self.commit()


@dataclass
class TableNormalizationMetrics:
    """Exact per-table normalization accounting."""

    source_file: str
    table_name: str
    input_accepted_rows: int = 0
    normalized_retained_rows: int = 0
    duplicate_rows_removed: int = 0
    invalid_rows_rejected: int = 0
    dates_normalized_count: int = 0
    invalid_dates_rejected: int = 0
    unit_conversions_count: int = 0
    unknown_units_rejected: int = 0
    medications_mapped_rxnorm: int = 0
    medications_mapped_parsed: int = 0
    medications_unresolved: int = 0
    combination_medications_count: int = 0

    def verify_accounting(self) -> None:
        """Enforce: input_accepted_rows = retained + duplicates_removed + invalid_rejected."""
        accounted = (
            self.normalized_retained_rows
            + self.duplicate_rows_removed
            + self.invalid_rows_rejected
        )
        if self.input_accepted_rows != accounted:
            raise ValueError(
                f"Normalization accounting mismatch for {self.source_file}: "
                f"{self.input_accepted_rows} != {accounted}"
            )


@dataclass
class NormalizationReportData:
    """Complete Phase 2 normalization report payload."""

    run_id: str
    started_at_utc: str
    finished_at_utc: str
    duration_seconds: float
    status: Literal["completed", "failed"]
    source_dataset: str
    rule_versions: Dict[str, str]
    files: List[TableNormalizationMetrics]
    totals: Dict[str, int]
    missing_value_statistics: Dict[str, Dict[str, int]]
    quality_summary: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "started_at_utc": self.started_at_utc,
            "finished_at_utc": self.finished_at_utc,
            "duration_seconds": round(self.duration_seconds, 3),
            "status": self.status,
            "source_dataset": self.source_dataset,
            "rule_versions": self.rule_versions,
            "files": [asdict(f) for f in self.files],
            "totals": self.totals,
            "missing_value_statistics": self.missing_value_statistics,
            "quality_summary": self.quality_summary,
            "error_message": self.error_message,
        }


def write_normalization_report(report: NormalizationReportData, output_path: Path) -> None:
    """Write normalization_report.json atomically."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = output_path.with_suffix(".json.tmp")
    temp_path.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
    temp_path.replace(output_path)


def load_normalization_report(report_path: Path) -> Optional[Dict[str, Any]]:
    """Load persisted normalization_report.json if present."""
    if not report_path.exists() or not report_path.is_file():
        return None
    return json.loads(report_path.read_text(encoding="utf-8"))

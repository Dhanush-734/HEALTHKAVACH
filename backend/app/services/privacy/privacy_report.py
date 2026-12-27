"""Privacy audit report persistence (strictly non-PII, never contains secrets or offsets)."""

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from typing import Any, Dict, Literal, Optional


@dataclass
class PrivacyReportData:
    """Phase 3 Privacy Shield audit report."""

    run_id: str
    started_at_utc: str
    finished_at_utc: str
    duration_seconds: float
    status: Literal["completed", "failed"]
    privacy_transformation_version: str
    pseudonymized_patients: int
    identifiers_replaced_by_category: Dict[str, int]
    personal_fields_removed_count: int
    birth_dates_removed_count: int
    ages_calculated_count: int
    ages_capped_at_90_count: int
    dates_shifted_count: int
    table_counts: Dict[str, int]
    leak_scan: Dict[str, Any] = field(default_factory=dict)
    validation_checks: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        payload["duration_seconds"] = round(self.duration_seconds, 3)
        return payload


def write_privacy_report(report: PrivacyReportData, output_path: Path) -> None:
    """Atomically write reports/privacy_report.json."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = output_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
    tmp.replace(output_path)


def load_privacy_report(report_path: Path) -> Optional[Dict[str, Any]]:
    """Load persisted privacy_report.json if present."""
    if not report_path.exists() or not report_path.is_file():
        return None
    return json.loads(report_path.read_text(encoding="utf-8"))

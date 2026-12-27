"""PII-free research audit report persistence."""

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class ResearchReportData:
    """Aggregate, non-PII report for the Phase 4 clinical research engine."""

    run_id: str
    executed_at_utc: str
    duration_seconds: float
    status: str
    research_question: str
    query_version: str
    data_sources: List[str]
    rule_definitions: Dict[str, str]
    challenge_result: Dict[str, Any]
    stage_metrics: Dict[str, Dict[str, Any]]
    exclusion_metrics: Dict[str, Dict[str, Any]]
    suppression_decisions: List[str]
    validation_status: Dict[str, Any]
    known_limitations: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        payload["duration_seconds"] = round(self.duration_seconds, 3)
        return payload


def write_research_report(report: ResearchReportData, output_path: Path) -> None:
    """Atomically write reports/research_report.json."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = output_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
    tmp.replace(output_path)


def load_research_report(report_path: Path) -> Optional[Dict[str, Any]]:
    """Load persisted research_report.json if present."""
    if not report_path.exists() or not report_path.is_file():
        return None
    return json.loads(report_path.read_text(encoding="utf-8"))

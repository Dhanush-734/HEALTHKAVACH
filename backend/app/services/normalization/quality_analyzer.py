"""Transparent, formula-documented Clinical Data Quality Analyzer (Phase 2)."""

from dataclasses import asdict, dataclass
from typing import Any, Dict, List


QUALITY_FORMULAS: Dict[str, str] = {
    "completeness": "(total_expected_cells - missing_cells) / total_expected_cells",
    "validity": "normalized_retained_rows / (normalized_retained_rows + invalid_rows_rejected)",
    "consistency": "(normalized_retained_rows - unresolved_terminology_rows) / normalized_retained_rows",
    "terminology_resolution_rate": "mapped_medication_rows / total_retained_medication_rows",
}


@dataclass(frozen=True)
class TableQualityMetrics:
    """Computed quality metrics for a single normalized table."""

    table_name: str
    completeness: float
    validity: float
    consistency: float
    expected_cells: int
    missing_cells: int


@dataclass(frozen=True)
class QualitySummary:
    """Platform-wide Phase 2 quality intelligence summary."""

    overall_completeness: float
    overall_validity: float
    overall_consistency: float
    terminology_resolution_rate: float
    tables: List[TableQualityMetrics]
    formulas: Dict[str, str]

    def to_dict(self) -> Dict[str, Any]:
        """Serialize quality summary to dictionary."""
        return {
            "overall_completeness": self.overall_completeness,
            "overall_validity": self.overall_validity,
            "overall_consistency": self.overall_consistency,
            "terminology_resolution_rate": self.terminology_resolution_rate,
            "tables": [asdict(t) for t in self.tables],
            "formulas": self.formulas,
        }


def compute_quality_summary(
    *,
    table_stats: List[Dict[str, int]],
    total_medications_retained: int,
    unresolved_medications: int,
) -> QualitySummary:
    """Compute transparent, non-fabricated quality ratios using documented formulas."""
    table_metrics: List[TableQualityMetrics] = []
    sum_expected_cells = 0
    sum_missing_cells = 0
    sum_retained = 0
    sum_invalid = 0

    for item in table_stats:
        expected_cells = item["expected_cells"]
        missing_cells = item["missing_cells"]
        retained = item["retained_rows"]
        invalid = item["invalid_rejected_rows"]
        unresolved = item.get("unresolved_rows", 0)

        completeness = (
            round((expected_cells - missing_cells) / expected_cells, 6)
            if expected_cells > 0
            else 1.0
        )
        validity = (
            round(retained / (retained + invalid), 6)
            if (retained + invalid) > 0
            else 1.0
        )
        consistency = (
            round((retained - unresolved) / retained, 6)
            if retained > 0
            else 1.0
        )

        table_metrics.append(
            TableQualityMetrics(
                table_name=item["table_name"],
                completeness=completeness,
                validity=validity,
                consistency=consistency,
                expected_cells=expected_cells,
                missing_cells=missing_cells,
            )
        )

        sum_expected_cells += expected_cells
        sum_missing_cells += missing_cells
        sum_retained += retained
        sum_invalid += invalid

    overall_completeness = (
        round((sum_expected_cells - sum_missing_cells) / sum_expected_cells, 6)
        if sum_expected_cells > 0
        else 1.0
    )
    overall_validity = (
        round(sum_retained / (sum_retained + sum_invalid), 6)
        if (sum_retained + sum_invalid) > 0
        else 1.0
    )
    overall_consistency = (
        round((sum_retained - unresolved_medications) / sum_retained, 6)
        if sum_retained > 0
        else 1.0
    )
    terminology_resolution_rate = (
        round(
            (total_medications_retained - unresolved_medications)
            / total_medications_retained,
            6,
        )
        if total_medications_retained > 0
        else 1.0
    )

    return QualitySummary(
        overall_completeness=overall_completeness,
        overall_validity=overall_validity,
        overall_consistency=overall_consistency,
        terminology_resolution_rate=terminology_resolution_rate,
        tables=table_metrics,
        formulas=QUALITY_FORMULAS,
    )

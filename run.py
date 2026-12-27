"""HEALTH KAVACH AI — Root CLI entry point (Phase 1: Validation + Smart Ingestion)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import PROJECT_ROOT, get_settings  # noqa: E402
from app.core.logging import configure_logging  # noqa: E402
from app.services.ingestion import ClinicalIngestionService, IngestionReportData  # noqa: E402
from app.services.ingestion.validator import (  # noqa: E402
    DatasetValidationResult,
    validate_dataset_folder,
)
from app.services.normalization import (  # noqa: E402
    ClinicalNormalizationService,
    NormalizationReportData,
)
from app.services.privacy import (  # noqa: E402
    PrivacyReportData,
    PrivacyShieldService,
)
from app.services.research import ClinicalResearchService, ResearchReportData  # noqa: E402
from app.utils.paths import resolve_project_path  # noqa: E402


def _format_size_mb(size_bytes: int) -> str:
    """Convert byte size to human-readable megabytes."""
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def _print_validation_report(result: DatasetValidationResult) -> None:
    """Print pre-flight validation summary without exposing any patient data or rows."""
    print("HEALTH KAVACH AI — Dataset Pre-Flight Validation")
    print("=" * 56)
    print(f"Dataset directory exists : {'YES' if result.folder_exists else 'NO'}")
    print(f"Path is directory        : {'YES' if result.is_directory else 'NO'}")

    if result.files:
        print("\nRequired CSV Files:")
        for item in result.files:
            status = "PASS" if item.is_valid else "FAIL"
            size_str = _format_size_mb(item.size_bytes)
            print(
                f"  [{status}] {item.filename:<18} | "
                f"Size: {size_str:<10} | "
                f"Columns: {item.column_count}"
            )
            if item.missing_columns:
                print(f"         Missing schema columns: {', '.join(item.missing_columns)}")
            elif item.error:
                print(f"         Error: {item.error}")

    if result.errors:
        print("\nValidation Errors:")
        for err in result.errors:
            print(f"  - {err}")


def _print_ingestion_report(report: IngestionReportData) -> None:
    """Print non-PII ingestion accounting summary."""
    print("\nHEALTH KAVACH AI — Phase 1 Ingestion Summary")
    print("=" * 56)
    print(f"Run ID   : {report.run_id}")
    print(f"Status   : {report.status.upper()}")
    print(f"Duration : {report.duration_seconds:.3f}s")

    if report.files:
        print("\nPer-File Row Accounting:")
        for fm in report.files:
            print(
                f"  {fm.source_file:<18} | "
                f"Input: {fm.total_input_rows:<9} | "
                f"Accepted: {fm.accepted_rows:<9} | "
                f"Rejected: {fm.rejected_rows:<7}"
            )

    print("\nAggregate Totals:")
    print(f"  Total Input Rows : {report.totals['total_input_rows']}")
    print(f"  Accepted Rows    : {report.totals['accepted_rows']}")
    print(f"  Rejected Rows    : {report.totals['rejected_rows']}")
    print("  Rejection Breakdown:", report.rejection_categories)

    if report.error_message:
        print(f"\nError: {report.error_message}")


def _print_normalization_report(report: NormalizationReportData) -> None:
    """Print non-PII Phase 2 normalization accounting summary."""
    print("\nHEALTH KAVACH AI — Phase 2 Normalization Summary")
    print("=" * 56)
    print(f"Run ID   : {report.run_id}")
    print(f"Status   : {report.status.upper()}")
    print(f"Duration : {report.duration_seconds:.3f}s")

    if report.files:
        print("\nPer-Table Normalization Accounting:")
        for fm in report.files:
            print(
                f"  {fm.source_file:<18} | "
                f"In: {fm.input_accepted_rows:<9} | "
                f"Retained: {fm.normalized_retained_rows:<9} | "
                f"Dups: {fm.duplicate_rows_removed:<6} | "
                f"Rejected: {fm.invalid_rows_rejected:<6}"
            )

    print("\nAggregate Totals:", report.totals)
    if report.error_message:
        print(f"\nError: {report.error_message}")


def _print_privacy_report(report: PrivacyReportData) -> None:
    """Print non-PII Phase 3 privacy transformation summary."""
    print("\nHEALTH KAVACH AI — Phase 3 Privacy Shield Summary")
    print("=" * 56)
    print(f"Run ID               : {report.run_id}")
    print(f"Status               : {report.status.upper()}")
    print(f"Duration             : {report.duration_seconds:.3f}s")
    print(f"Pseudonymized Pts    : {report.pseudonymized_patients}")
    print(f"Identifiers Replaced : {report.identifiers_replaced_by_category}")
    print(f"Birth Dates Removed  : {report.birth_dates_removed_count}")
    print(f"Ages Calculated      : {report.ages_calculated_count} (capped at 90: {report.ages_capped_at_90_count})")
    print(f"Dates Shifted        : {report.dates_shifted_count}")
    print(f"Leak Scan Passed     : {report.leak_scan.get('passed')}")
    print(f"Validation Checks    : {report.validation_checks}")
    if report.error_message:
        print(f"\nError: {report.error_message}")


def _print_research_report(report: ResearchReportData) -> None:
    """Print non-PII Phase 4 research challenge summary."""
    print("\nHEALTH KAVACH AI — Phase 4 Clinical Research Summary")
    print("=" * 56)
    print(f"Run ID           : {report.run_id}")
    print(f"Question         : {report.research_question}")
    print(f"Challenge Result : {report.challenge_result}")
    print(f"Stage Metrics    : {report.stage_metrics}")
    print(f"Exclusions       : {report.exclusion_metrics}")
    print(f"Suppressions     : {report.suppression_decisions}")


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="run.py",
        description="HEALTH KAVACH AI CLI — Validates dataset folder and runs clinical data pipeline.",
    )
    parser.add_argument(
        "--data",
        required=True,
        help="Path to the external dataset folder containing the four clinical CSV files.",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Only validate folder and CSV schemas without ingesting into DuckDB.",
    )
    parser.add_argument(
        "--ingest-only",
        action="store_true",
        help="Run only Phase 1 ingestion after folder validation.",
    )
    parser.add_argument(
        "--normalize-only",
        action="store_true",
        help="Run Phase 2 normalization directly on existing raw_* DuckDB tables.",
    )
    parser.add_argument(
        "--privacy-only",
        action="store_true",
        help="Run Phase 3 Privacy Shield directly on existing norm_* DuckDB tables.",
    )
    parser.add_argument(
        "--research-only",
        action="store_true",
        help="Run Phase 4 clinical research challenge query on existing secure_* DuckDB tables.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Execute dataset validation, Phase 1 ingestion, and optional Phase 2 normalization."""
    configure_logging()
    parser = build_parser()
    args = parser.parse_args(argv)

    settings = get_settings()
    duckdb_path = resolve_project_path(settings.duckdb_path, PROJECT_ROOT)
    reports_dir = resolve_project_path(settings.reports_dir, PROJECT_ROOT)

    if args.research_only:
        res_service = ClinicalResearchService(
            duckdb_path=duckdb_path,
            reports_dir=reports_dir,
            min_cohort_threshold=settings.min_cohort_threshold,
        )
        res_report = res_service.run_challenge_query()
        _print_research_report(res_report)
        return 0

    if args.privacy_only:
        priv_service = PrivacyShieldService(
            duckdb_path=duckdb_path,
            reports_dir=reports_dir,
            hmac_secret=settings.hmac_secret,
        )
        priv_report = priv_service.run_privacy_shield()
        _print_privacy_report(priv_report)
        return 0 if priv_report.status == "completed" else 1

    if args.normalize_only:
        norm_service = ClinicalNormalizationService(
            duckdb_path=duckdb_path,
            reports_dir=reports_dir,
        )
        norm_report = norm_service.run_normalization(source_dataset=str(Path(args.data).name))
        _print_normalization_report(norm_report)
        return 0 if norm_report.status == "completed" else 1

    validation = validate_dataset_folder(args.data)
    _print_validation_report(validation)
    if not validation.is_valid:
        return 1

    if args.validate_only:
        print("\nOverall Status: PASS (Validation only)")
        return 0

    service = ClinicalIngestionService(
        duckdb_path=duckdb_path,
        reports_dir=reports_dir,
    )
    report = service.run_ingestion(args.data)
    _print_ingestion_report(report)
    if report.status != "completed":
        return 1

    if args.ingest_only:
        return 0

    norm_service = ClinicalNormalizationService(
        duckdb_path=duckdb_path,
        reports_dir=reports_dir,
    )
    norm_report = norm_service.run_normalization(source_dataset=str(Path(args.data).name))
    _print_normalization_report(norm_report)
    if norm_report.status != "completed":
        return 1

    priv_service = PrivacyShieldService(
        duckdb_path=duckdb_path,
        reports_dir=reports_dir,
        hmac_secret=settings.hmac_secret,
    )
    priv_report = priv_service.run_privacy_shield()
    _print_privacy_report(priv_report)
    if priv_report.status != "completed":
        return 1

    res_service = ClinicalResearchService(
        duckdb_path=duckdb_path,
        reports_dir=reports_dir,
        min_cohort_threshold=settings.min_cohort_threshold,
    )
    res_report = res_service.run_challenge_query()
    _print_research_report(res_report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

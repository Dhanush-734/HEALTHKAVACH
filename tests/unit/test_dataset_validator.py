"""Unit tests for Phase 0 dataset folder validation and PII log redaction."""

import logging
from pathlib import Path

from app.core.logging import SensitiveDataRedactionFilter
from app.models.dataset_contracts import DATASET_CONTRACTS
from app.services.ingestion.validator import validate_dataset_folder


def _write_schema_only_csvs(target_dir: Path, skip: str | None = None) -> None:
    """Create header-only CSV files matching the dataset schema contract."""
    for contract in DATASET_CONTRACTS:
        if contract.filename == skip:
            continue
        csv_file = target_dir / contract.filename
        csv_file.write_text(",".join(contract.required_columns) + "\n", encoding="utf-8")


def test_validate_dataset_folder_passes_for_valid_headers(tmp_path: Path) -> None:
    _write_schema_only_csvs(tmp_path)
    result = validate_dataset_folder(tmp_path)
    assert result.is_valid is True
    assert len(result.files) == 4
    assert all(item.header_valid for item in result.files)


def test_validate_dataset_folder_fails_when_missing_directory(tmp_path: Path) -> None:
    missing = tmp_path / "nonexistent"
    result = validate_dataset_folder(missing)
    assert result.is_valid is False
    assert result.folder_exists is False


def test_validate_dataset_folder_fails_when_csv_missing(tmp_path: Path) -> None:
    _write_schema_only_csvs(tmp_path, skip="observations.csv")
    result = validate_dataset_folder(tmp_path)
    assert result.is_valid is False
    assert any("observations.csv" in err for err in result.errors)


def test_validate_dataset_folder_fails_when_required_column_missing(tmp_path: Path) -> None:
    _write_schema_only_csvs(tmp_path)
    (tmp_path / "patients.csv").write_text("Id,BIRTHDATE\n", encoding="utf-8")
    result = validate_dataset_folder(tmp_path)
    assert result.is_valid is False
    patients_status = next(f for f in result.files if f.filename == "patients.csv")
    assert patients_status.header_valid is False
    assert "SSN" in patients_status.missing_columns


def test_logging_redaction_filter_masks_sensitive_tokens() -> None:
    log_filter = SensitiveDataRedactionFilter()
    record = logging.LogRecord(
        name="cliniq.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Check ssn=123-45-6789 and patient_id=abc123",
        args=(),
        exc_info=None,
    )
    assert log_filter.filter(record) is True
    assert "123-45-6789" not in record.msg
    assert "abc123" not in record.msg

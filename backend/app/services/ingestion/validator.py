"""Dataset folder validation for Phase 0 without reading or exposing patient records."""

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from app.models.dataset_contracts import DATASET_CONTRACTS, CsvTableContract


@dataclass(frozen=True)
class FileValidationStatus:
    """Validation result for a single required CSV file."""

    filename: str
    exists: bool
    is_file: bool
    size_bytes: int
    header_valid: bool
    column_count: int
    missing_columns: List[str] = field(default_factory=list)
    error: Optional[str] = None

    @property
    def is_valid(self) -> bool:
        """Return True when file exists, is non-empty, and matches header contract."""
        return (
            self.exists
            and self.is_file
            and self.size_bytes > 0
            and self.header_valid
            and self.error is None
        )


@dataclass(frozen=True)
class DatasetValidationResult:
    """Aggregate dataset folder validation outcome."""

    folder_path: str
    folder_exists: bool
    is_directory: bool
    files: List[FileValidationStatus]
    errors: List[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        """Return True when directory and all four required CSV files pass validation."""
        return (
            self.folder_exists
            and self.is_directory
            and len(self.files) == len(DATASET_CONTRACTS)
            and all(item.is_valid for item in self.files)
            and not self.errors
        )


def _validate_single_csv(folder: Path, contract: CsvTableContract) -> FileValidationStatus:
    """Validate file presence and header row only; never read data rows."""
    target = folder / contract.filename
    if not target.exists():
        return FileValidationStatus(
            filename=contract.filename,
            exists=False,
            is_file=False,
            size_bytes=0,
            header_valid=False,
            column_count=0,
            missing_columns=list(contract.required_columns),
            error="File not found.",
        )

    if not target.is_file():
        return FileValidationStatus(
            filename=contract.filename,
            exists=True,
            is_file=False,
            size_bytes=0,
            header_valid=False,
            column_count=0,
            missing_columns=list(contract.required_columns),
            error="Path is not a regular file.",
        )

    size_bytes = target.stat().st_size
    if size_bytes == 0:
        return FileValidationStatus(
            filename=contract.filename,
            exists=True,
            is_file=True,
            size_bytes=0,
            header_valid=False,
            column_count=0,
            missing_columns=list(contract.required_columns),
            error="CSV file is empty.",
        )

    try:
        with target.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader, None)
    except OSError as exc:
        return FileValidationStatus(
            filename=contract.filename,
            exists=True,
            is_file=True,
            size_bytes=size_bytes,
            header_valid=False,
            column_count=0,
            missing_columns=list(contract.required_columns),
            error=f"Unable to read file header: {exc.__class__.__name__}",
        )

    if not header:
        return FileValidationStatus(
            filename=contract.filename,
            exists=True,
            is_file=True,
            size_bytes=size_bytes,
            header_valid=False,
            column_count=0,
            missing_columns=list(contract.required_columns),
            error="CSV header row is missing.",
        )

    normalized_header = [col.strip() for col in header]
    missing = [col for col in contract.required_columns if col not in normalized_header]
    return FileValidationStatus(
        filename=contract.filename,
        exists=True,
        is_file=True,
        size_bytes=size_bytes,
        header_valid=len(missing) == 0,
        column_count=len(normalized_header),
        missing_columns=missing,
        error=None if not missing else "Missing required schema columns.",
    )


def validate_dataset_folder(folder_path: str | Path) -> DatasetValidationResult:
    """Validate that folder_path exists and contains all four required clinical CSVs."""
    folder = Path(folder_path).expanduser().resolve()
    if not folder.exists():
        return DatasetValidationResult(
            folder_path=str(folder),
            folder_exists=False,
            is_directory=False,
            files=[],
            errors=["Dataset folder does not exist."],
        )

    if not folder.is_dir():
        return DatasetValidationResult(
            folder_path=str(folder),
            folder_exists=True,
            is_directory=False,
            files=[],
            errors=["Provided dataset path is not a directory."],
        )

    file_statuses = [_validate_single_csv(folder, contract) for contract in DATASET_CONTRACTS]
    errors = [
        f"{status.filename}: {status.error}"
        for status in file_statuses
        if status.error is not None
    ]

    return DatasetValidationResult(
        folder_path=str(folder),
        folder_exists=True,
        is_directory=True,
        files=file_statuses,
        errors=errors,
    )

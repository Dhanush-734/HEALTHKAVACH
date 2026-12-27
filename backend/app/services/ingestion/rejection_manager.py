"""Safe rejection logging without storing any patient identifiers or row values."""

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Literal, Optional

RejectionCategory = Literal[
    "malformed_row",
    "missing_required_field",
    "invalid_date",
    "unknown_patient",
]

REJECTION_COLUMNS = (
    "source_file",
    "source_line_number",
    "rejection_reason",
    "rejection_category",
)


@dataclass(frozen=True)
class RejectionRecord:
    """Safe metadata record for a rejected CSV row."""

    source_file: str
    source_line_number: int
    rejection_reason: str
    rejection_category: RejectionCategory


class RejectionManager:
    """Streams safe rejection metadata to reports/rejected_rows.csv atomically."""

    def __init__(self, output_path: Path) -> None:
        self.output_path = output_path
        self._temp_path = output_path.with_suffix(".csv.tmp")
        self._handle: Optional[IO[str]] = None
        self._writer: Optional[csv.writer] = None
        self.total_written = 0

    def __enter__(self) -> "RejectionManager":
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = self._temp_path.open("w", encoding="utf-8", newline="")
        self._writer = csv.writer(self._handle)
        self._writer.writerow(REJECTION_COLUMNS)
        return self

    def record(
        self,
        source_file: str,
        source_line_number: int,
        rejection_reason: str,
        rejection_category: RejectionCategory,
    ) -> None:
        """Write a single safe rejection metadata row."""
        if self._writer is None:
            raise RuntimeError("RejectionManager must be used as a context manager.")
        self._writer.writerow(
            (source_file, source_line_number, rejection_reason, rejection_category)
        )
        self.total_written += 1

    def commit(self) -> None:
        """Flush and atomically replace target rejected_rows.csv."""
        if self._handle is not None:
            self._handle.flush()
            self._handle.close()
            self._handle = None
            self._writer = None
        if self._temp_path.exists():
            self._temp_path.replace(self.output_path)

    def abort(self) -> None:
        """Close and remove temporary file on failed ingestion run."""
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

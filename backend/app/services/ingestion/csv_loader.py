"""Memory-efficient chunked CSV streaming loader with line number tracking."""

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List, Optional, Tuple


@dataclass(frozen=True)
class CsvRowItem:
    """Represents a single streamed CSV row with its 1-based source line number."""

    line_number: int
    raw_values: Optional[List[str]]
    malformed_reason: Optional[str] = None


def stream_csv_chunks(
    csv_path: Path,
    expected_columns: Tuple[str, ...],
    chunk_size: int = 25000,
) -> Iterator[List[CsvRowItem]]:
    """Stream CSV rows in fixed-size chunks without loading the entire file into memory.

    Detects column-count mismatches and CSV parsing errors per row while tracking
    exact 1-based source line numbers (header is line 1, data starts at line 2).
    """
    expected_len = len(expected_columns)
    chunk: List[CsvRowItem] = []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if header is None:
            raise ValueError(f"CSV file '{csv_path.name}' has no header row.")

        normalized_header = [col.strip() for col in header]
        if tuple(normalized_header) != expected_columns:
            missing = [c for c in expected_columns if c not in normalized_header]
            extra = [c for c in normalized_header if c not in expected_columns]
            raise ValueError(
                f"Header mismatch in '{csv_path.name}' "
                f"(missing={missing}, unexpected={extra})."
            )

        line_number = 1
        while True:
            line_number += 1
            try:
                row = next(reader)
            except StopIteration:
                break
            except (csv.Error, UnicodeDecodeError) as exc:
                chunk.append(
                    CsvRowItem(
                        line_number=line_number,
                        raw_values=None,
                        malformed_reason=f"CSV parse error: {exc.__class__.__name__}",
                    )
                )
            else:
                if len(row) != expected_len:
                    chunk.append(
                        CsvRowItem(
                            line_number=line_number,
                            raw_values=None,
                            malformed_reason=(
                                f"Column count mismatch: expected {expected_len}, "
                                f"got {len(row)}"
                            ),
                        )
                    )
                else:
                    chunk.append(
                        CsvRowItem(
                            line_number=line_number,
                            raw_values=row,
                            malformed_reason=None,
                        )
                    )

            if len(chunk) >= chunk_size:
                yield chunk
                chunk = []

    if chunk:
        yield chunk

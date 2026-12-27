"""DuckDB connection boundary, staging/accepted tables, and transactional persistence."""

from pathlib import Path
import threading
from typing import TYPE_CHECKING, Dict, List, Sequence, Tuple
import duckdb
import pandas as pd

_DUCKDB_THREAD_LOCK = threading.RLock()

from app.models.dataset_contracts import DATASET_CONTRACTS

if TYPE_CHECKING:
    from app.services.ingestion.ingestion_report import IngestionReportData
    from app.services.normalization.normalization_report import NormalizationReportData
    from app.services.privacy.privacy_report import PrivacyReportData

_TABLE_SPECS: Tuple[Tuple[str, Tuple[str, ...]], ...] = tuple(
    (contract.filename.removesuffix(".csv"), contract.required_columns)
    for contract in DATASET_CONTRACTS
)

PROVENANCE_COLUMNS: Tuple[str, ...] = (
    "_ingestion_run_id",
    "_source_file",
    "_source_line_number",
    "_ingested_at_utc",
)


class DuckDBManager:
    """Manages DuckDB analytical database path boundaries and transactional storage."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path

    def get_engine_version(self) -> str:
        """Return installed DuckDB engine version without creating database files."""
        return duckdb.__version__

    def verify_in_memory_engine(self) -> bool:
        """Verify DuckDB runtime works via an ephemeral in-memory connection."""
        conn = duckdb.connect(database=":memory:")
        try:
            row = conn.execute("SELECT 1").fetchone()
            return row == (1,)
        finally:
            conn.close()

    def connect(self) -> duckdb.DuckDBPyConnection:
        """Open a persistent DuckDB connection, creating parent directory if needed."""
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        return duckdb.connect(database=str(self.database_path))

    def connect_read_only(self) -> duckdb.DuckDBPyConnection:
        """Open a read-only DuckDB connection for safe concurrent read queries."""
        return duckdb.connect(database=str(self.database_path), read_only=True)

    @staticmethod
    def thread_lock() -> threading.RLock:
        """Return shared re-entrant lock protecting DuckDB file connections on Windows."""
        return _DUCKDB_THREAD_LOCK

    def initialize_ingestion_schema(self, conn: duckdb.DuckDBPyConnection) -> None:
        """Create staging, accepted, and ingestion accounting tables if absent."""
        for table_name, columns in _TABLE_SPECS:
            source_defs = ", ".join(f'"{col}" VARCHAR' for col in columns)
            prov_defs = (
                '"_ingestion_run_id" VARCHAR, '
                '"_source_file" VARCHAR, '
                '"_source_line_number" BIGINT, '
                '"_ingested_at_utc" VARCHAR'
            )
            col_sql = f"{source_defs}, {prov_defs}"
            conn.execute(f"CREATE TABLE IF NOT EXISTS stg_{table_name} ({col_sql})")
            conn.execute(f"CREATE TABLE IF NOT EXISTS raw_{table_name} ({col_sql})")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ingestion_runs (
                run_id VARCHAR PRIMARY KEY,
                started_at_utc VARCHAR,
                finished_at_utc VARCHAR,
                duration_seconds DOUBLE,
                status VARCHAR,
                total_input_rows BIGINT,
                total_accepted_rows BIGINT,
                total_rejected_rows BIGINT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ingestion_file_metrics (
                run_id VARCHAR,
                source_file VARCHAR,
                status VARCHAR,
                total_input_rows BIGINT,
                accepted_rows BIGINT,
                rejected_rows BIGINT,
                missing_required_field_count BIGINT,
                invalid_date_count BIGINT,
                unknown_patient_count BIGINT,
                malformed_row_count BIGINT
            )
            """
        )

    def clear_staging(self, conn: duckdb.DuckDBPyConnection) -> None:
        """Clear all staging tables prior to a fresh ingestion run."""
        for table_name, _ in _TABLE_SPECS:
            conn.execute(f"DELETE FROM stg_{table_name}")

    def insert_staging_chunk(
        self,
        conn: duckdb.DuckDBPyConnection,
        table_name: str,
        columns: Sequence[str],
        rows: List[Tuple[object, ...]],
    ) -> None:
        """Bulk-insert a validated chunk into staging table via registered DataFrame."""
        if not rows:
            return
        all_cols = list(columns) + list(PROVENANCE_COLUMNS)
        df = pd.DataFrame.from_records(rows, columns=all_cols)
        conn.register("_cliniq_chunk_df", df)
        try:
            conn.execute(f"INSERT INTO stg_{table_name} SELECT * FROM _cliniq_chunk_df")
        finally:
            conn.unregister("_cliniq_chunk_df")

    def promote_staging_to_accepted(
        self,
        conn: duckdb.DuckDBPyConnection,
        report: "IngestionReportData",
    ) -> None:
        """Atomically replace accepted tables from staging so repeated runs stay duplicate-free."""
        conn.execute("BEGIN TRANSACTION")
        try:
            for table_name, _ in _TABLE_SPECS:
                conn.execute(f"DELETE FROM raw_{table_name}")
                conn.execute(
                    f"INSERT INTO raw_{table_name} SELECT * FROM stg_{table_name}"
                )

            conn.execute(
                """
                INSERT OR REPLACE INTO ingestion_runs
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    report.run_id,
                    report.started_at_utc,
                    report.finished_at_utc,
                    report.duration_seconds,
                    report.status,
                    report.totals["total_input_rows"],
                    report.totals["accepted_rows"],
                    report.totals["rejected_rows"],
                ],
            )
            conn.execute(
                "DELETE FROM ingestion_file_metrics WHERE run_id = ?",
                [report.run_id],
            )
            for fm in report.files:
                conn.execute(
                    """
                    INSERT INTO ingestion_file_metrics
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        report.run_id,
                        fm.source_file,
                        fm.status,
                        fm.total_input_rows,
                        fm.accepted_rows,
                        fm.rejected_rows,
                        fm.missing_required_field_count,
                        fm.invalid_date_count,
                        fm.unknown_patient_count,
                        fm.malformed_row_count,
                    ],
                )
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise

    def get_accepted_table_counts(self) -> Dict[str, int]:
        """Return row counts of accepted tables if the database exists."""
        if not self.database_path.exists():
            return {table_name: 0 for table_name, _ in _TABLE_SPECS}
        with _DUCKDB_THREAD_LOCK:
            conn = duckdb.connect(database=str(self.database_path), read_only=True)
            try:
                counts: Dict[str, int] = {}
                for table_name, _ in _TABLE_SPECS:
                    exists = conn.execute(
                        "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = ?",
                        [f"raw_{table_name}"],
                    ).fetchone()[0]
                    if exists:
                        counts[table_name] = int(
                            conn.execute(f"SELECT COUNT(*) FROM raw_{table_name}").fetchone()[0]
                        )
                    else:
                        counts[table_name] = 0
                return counts
            finally:
                conn.close()

    def initialize_privacy_schema(
        self,
        conn: duckdb.DuckDBPyConnection,
        secure_table_columns: Dict[str, Tuple[str, ...]],
    ) -> None:
        """Create staging and final privacy-protected tables without altering norm_* or raw_*."""
        for table_name, cols in secure_table_columns.items():
            col_defs = ", ".join(
                f'"{col}" {dtype}'
                for col, dtype in zip(cols, self._column_types_for(cols))
            )
            conn.execute(f"CREATE TABLE IF NOT EXISTS stg_secure_{table_name} ({col_defs})")
            conn.execute(f"CREATE TABLE IF NOT EXISTS secure_{table_name} ({col_defs})")
            conn.execute(f"DELETE FROM stg_secure_{table_name}")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS privacy_runs (
                run_id VARCHAR PRIMARY KEY,
                started_at_utc VARCHAR,
                finished_at_utc VARCHAR,
                duration_seconds DOUBLE,
                status VARCHAR,
                pseudonymized_patients BIGINT,
                leak_scan_passed BOOLEAN
            )
            """
        )

    def insert_secure_staging_chunk(
        self,
        conn: duckdb.DuckDBPyConnection,
        table_name: str,
        columns: Tuple[str, ...],
        rows: List[Tuple[object, ...]],
    ) -> None:
        """Bulk-insert transformed rows into stg_secure_<table>."""
        if not rows:
            return
        df = pd.DataFrame.from_records(rows, columns=list(columns))
        conn.register("_cliniq_secure_chunk_df", df)
        try:
            conn.execute(
                f"INSERT INTO stg_secure_{table_name} SELECT * FROM _cliniq_secure_chunk_df"
            )
        finally:
            conn.unregister("_cliniq_secure_chunk_df")

    def promote_secure_tables(
        self,
        conn: duckdb.DuckDBPyConnection,
        table_names: Tuple[str, ...],
        report: "PrivacyReportData",
    ) -> None:
        """Atomically promote stg_secure_* to secure_* inside a transaction."""
        conn.execute("BEGIN TRANSACTION")
        try:
            for table_name in table_names:
                conn.execute(f"DELETE FROM secure_{table_name}")
                conn.execute(
                    f"INSERT INTO secure_{table_name} SELECT * FROM stg_secure_{table_name}"
                )
            conn.execute(
                """
                INSERT OR REPLACE INTO privacy_runs
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    report.run_id,
                    report.started_at_utc,
                    report.finished_at_utc,
                    report.duration_seconds,
                    report.status,
                    report.pseudonymized_patients,
                    bool(report.leak_scan.get("passed", False)),
                ],
            )
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise

    def get_secure_table_counts(self) -> Dict[str, int]:
        """Return row counts of secure_* tables if the database exists."""
        if not self.database_path.exists():
            return {table_name: 0 for table_name, _ in _TABLE_SPECS}
        with _DUCKDB_THREAD_LOCK:
            conn = duckdb.connect(database=str(self.database_path), read_only=True)
            try:
                counts: Dict[str, int] = {}
                for table_name, _ in _TABLE_SPECS:
                    exists = conn.execute(
                        "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = ?",
                        [f"secure_{table_name}"],
                    ).fetchone()[0]
                    if exists:
                        counts[table_name] = int(
                            conn.execute(f"SELECT COUNT(*) FROM secure_{table_name}").fetchone()[0]
                        )
                    else:
                        counts[table_name] = 0
                return counts
            finally:
                conn.close()

    def initialize_normalization_schema(
        self,
        conn: duckdb.DuckDBPyConnection,
        norm_table_columns: Dict[str, Tuple[str, ...]],
    ) -> None:
        """Create staging and final normalized tables without altering raw_* tables."""
        for table_name, cols in norm_table_columns.items():
            col_defs = ", ".join(
                f'"{col}" {dtype}'
                for col, dtype in zip(cols, self._column_types_for(cols))
            )
            conn.execute(f"CREATE TABLE IF NOT EXISTS stg_norm_{table_name} ({col_defs})")
            conn.execute(f"CREATE TABLE IF NOT EXISTS norm_{table_name} ({col_defs})")
            conn.execute(f"DELETE FROM stg_norm_{table_name}")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS normalization_runs (
                run_id VARCHAR PRIMARY KEY,
                started_at_utc VARCHAR,
                finished_at_utc VARCHAR,
                duration_seconds DOUBLE,
                status VARCHAR,
                input_accepted_rows BIGINT,
                normalized_retained_rows BIGINT,
                duplicate_rows_removed BIGINT,
                invalid_rows_rejected BIGINT
            )
            """
        )

    @staticmethod
    def _column_types_for(cols: Tuple[str, ...]) -> List[str]:
        types: List[str] = []
        for col in cols:
            if col in ("_source_line_number", "age_at_first_metformin"):
                types.append("BIGINT")
            elif col in ("is_ongoing", "is_combination", "unit_was_converted", "age_capped_90"):
                types.append("BOOLEAN")
            elif col == "normalized_numeric_value":
                types.append("DOUBLE")
            else:
                types.append("VARCHAR")
        return types

    def insert_norm_staging_chunk(
        self,
        conn: duckdb.DuckDBPyConnection,
        table_name: str,
        columns: Tuple[str, ...],
        rows: List[Tuple[object, ...]],
    ) -> None:
        """Bulk-insert normalized chunk into stg_norm_<table>."""
        if not rows:
            return
        df = pd.DataFrame.from_records(rows, columns=list(columns))
        conn.register("_cliniq_norm_chunk_df", df)
        try:
            conn.execute(
                f"INSERT INTO stg_norm_{table_name} SELECT * FROM _cliniq_norm_chunk_df"
            )
        finally:
            conn.unregister("_cliniq_norm_chunk_df")

    def promote_normalized_tables(
        self,
        conn: duckdb.DuckDBPyConnection,
        table_names: Tuple[str, ...],
        report: "NormalizationReportData",
    ) -> None:
        """Atomically promote stg_norm_* to norm_* tables inside a transaction."""
        conn.execute("BEGIN TRANSACTION")
        try:
            for table_name in table_names:
                conn.execute(f"DELETE FROM norm_{table_name}")
                conn.execute(
                    f"INSERT INTO norm_{table_name} SELECT * FROM stg_norm_{table_name}"
                )
            conn.execute(
                """
                INSERT OR REPLACE INTO normalization_runs
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    report.run_id,
                    report.started_at_utc,
                    report.finished_at_utc,
                    report.duration_seconds,
                    report.status,
                    report.totals["input_accepted_rows"],
                    report.totals["normalized_retained_rows"],
                    report.totals["duplicate_rows_removed"],
                    report.totals["invalid_rows_rejected"],
                ],
            )
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise

    def get_normalized_table_counts(self) -> Dict[str, int]:
        """Return row counts of norm_* tables if the database exists."""
        if not self.database_path.exists():
            return {table_name: 0 for table_name, _ in _TABLE_SPECS}
        with _DUCKDB_THREAD_LOCK:
            conn = duckdb.connect(database=str(self.database_path), read_only=True)
            try:
                counts: Dict[str, int] = {}
                for table_name, _ in _TABLE_SPECS:
                    exists = conn.execute(
                        "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = ?",
                        [f"norm_{table_name}"],
                    ).fetchone()[0]
                    if exists:
                        counts[table_name] = int(
                            conn.execute(f"SELECT COUNT(*) FROM norm_{table_name}").fetchone()[0]
                        )
                    else:
                        counts[table_name] = 0
                return counts
            finally:
                conn.close()

    def initialize_privacy_schema(
        self,
        conn: duckdb.DuckDBPyConnection,
        secure_table_columns: Dict[str, Tuple[str, ...]],
    ) -> None:
        """Create staging and final privacy-protected tables without altering norm_* or raw_*."""
        for table_name, cols in secure_table_columns.items():
            col_defs = ", ".join(
                f'"{col}" {dtype}'
                for col, dtype in zip(cols, self._column_types_for(cols))
            )
            conn.execute(f"CREATE TABLE IF NOT EXISTS stg_secure_{table_name} ({col_defs})")
            conn.execute(f"CREATE TABLE IF NOT EXISTS secure_{table_name} ({col_defs})")
            conn.execute(f"DELETE FROM stg_secure_{table_name}")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS privacy_runs (
                run_id VARCHAR PRIMARY KEY,
                started_at_utc VARCHAR,
                finished_at_utc VARCHAR,
                duration_seconds DOUBLE,
                status VARCHAR,
                pseudonymized_patients BIGINT,
                leak_scan_passed BOOLEAN
            )
            """
        )

    def insert_secure_staging_chunk(
        self,
        conn: duckdb.DuckDBPyConnection,
        table_name: str,
        columns: Tuple[str, ...],
        rows: List[Tuple[object, ...]],
    ) -> None:
        """Bulk-insert transformed rows into stg_secure_<table>."""
        if not rows:
            return
        df = pd.DataFrame.from_records(rows, columns=list(columns))
        conn.register("_cliniq_secure_chunk_df", df)
        try:
            conn.execute(
                f"INSERT INTO stg_secure_{table_name} SELECT * FROM _cliniq_secure_chunk_df"
            )
        finally:
            conn.unregister("_cliniq_secure_chunk_df")

    def promote_secure_tables(
        self,
        conn: duckdb.DuckDBPyConnection,
        table_names: Tuple[str, ...],
        report: "PrivacyReportData",
    ) -> None:
        """Atomically promote stg_secure_* to secure_* inside a transaction."""
        conn.execute("BEGIN TRANSACTION")
        try:
            for table_name in table_names:
                conn.execute(f"DELETE FROM secure_{table_name}")
                conn.execute(
                    f"INSERT INTO secure_{table_name} SELECT * FROM stg_secure_{table_name}"
                )
            conn.execute(
                """
                INSERT OR REPLACE INTO privacy_runs
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    report.run_id,
                    report.started_at_utc,
                    report.finished_at_utc,
                    report.duration_seconds,
                    report.status,
                    report.pseudonymized_patients,
                    bool(report.leak_scan.get("passed", False)),
                ],
            )
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise

    def get_secure_table_counts(self) -> Dict[str, int]:
        """Return row counts of secure_* tables if the database exists."""
        if not self.database_path.exists():
            return {table_name: 0 for table_name, _ in _TABLE_SPECS}
        with _DUCKDB_THREAD_LOCK:
            conn = duckdb.connect(database=str(self.database_path), read_only=True)
            try:
                counts: Dict[str, int] = {}
                for table_name, _ in _TABLE_SPECS:
                    exists = conn.execute(
                        "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = ?",
                        [f"secure_{table_name}"],
                    ).fetchone()[0]
                    if exists:
                        counts[table_name] = int(
                            conn.execute(f"SELECT COUNT(*) FROM secure_{table_name}").fetchone()[0]
                        )
                    else:
                        counts[table_name] = 0
                return counts
            finally:
                conn.close()

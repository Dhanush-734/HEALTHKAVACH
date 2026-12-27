"""Automated privacy leak detection across DuckDB secure_* tables, reports, and logs."""

from dataclasses import asdict, dataclass, field
from pathlib import Path
import re
from typing import Any, Dict, Iterable, List, Set
import duckdb


FORBIDDEN_SECURE_COLUMNS: Set[str] = {
    "Id",
    "BIRTHDATE",
    "SSN",
    "DRIVERS",
    "PASSPORT",
    "PREFIX",
    "FIRST",
    "LAST",
    "SUFFIX",
    "MAIDEN",
    "ADDRESS",
    "CITY",
    "COUNTY",
    "ZIP",
    "BIRTHPLACE",
    "LAT",
    "LON",
}


@dataclass(frozen=True)
class SourceIdentifierIndex:
    """Internal-only index of known source identifiers; never serialized or logged."""

    patient_ids: Set[str]
    ssn_values: Set[str]
    drivers_values: Set[str]
    passport_values: Set[str]
    addresses: Set[str]
    full_names: Set[str]
    birthdates: Set[str]


@dataclass(frozen=True)
class LeakFinding:
    """Safe leak finding metadata without exposing matched sensitive strings."""

    location: str
    category: str
    match_count: int


@dataclass
class LeakScanResult:
    """Aggregate result of privacy leak scanning."""

    passed: bool
    locations_scanned: List[str] = field(default_factory=list)
    total_findings: int = 0
    findings: List[LeakFinding] = field(default_factory=list)
    limitations: str = (
        "Uses schema column checks, exact field-value matching in DuckDB secure_* tables, "
        "and boundary-aware token scanning (>=6 chars) in report/log files to prevent "
        "false positives on short clinical terms."
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "locations_scanned": self.locations_scanned,
            "total_findings": self.total_findings,
            "findings": [asdict(f) for f in self.findings],
            "limitations": self.limitations,
        }


def build_identifier_index_from_norm_patients(
    conn: duckdb.DuckDBPyConnection,
) -> SourceIdentifierIndex:
    """Collect known source identifiers internally from norm_patients."""
    rows = conn.execute(
        'SELECT "Id", "SSN", "DRIVERS", "PASSPORT", "ADDRESS", "FIRST", "LAST", "BIRTHDATE" '
        "FROM norm_patients"
    ).fetchall()

    patient_ids: Set[str] = set()
    ssn_values: Set[str] = set()
    drivers_values: Set[str] = set()
    passport_values: Set[str] = set()
    addresses: Set[str] = set()
    full_names: Set[str] = set()
    birthdates: Set[str] = set()

    for pid, ssn, drv, psp, addr, first, last, bdate in rows:
        if pid and str(pid).strip():
            patient_ids.add(str(pid).strip())
        if ssn and str(ssn).strip():
            ssn_values.add(str(ssn).strip())
        if drv and str(drv).strip():
            drivers_values.add(str(drv).strip())
        if psp and str(psp).strip():
            passport_values.add(str(psp).strip())
        if addr and len(str(addr).strip()) >= 6:
            addresses.add(str(addr).strip())
        if first and last and len(f"{first} {last}".strip()) >= 6:
            full_names.add(f"{str(first).strip()} {str(last).strip()}")
        if bdate and str(bdate).strip():
            birthdates.add(str(bdate).strip())

    return SourceIdentifierIndex(
        patient_ids=patient_ids,
        ssn_values=ssn_values,
        drivers_values=drivers_values,
        passport_values=passport_values,
        addresses=addresses,
        full_names=full_names,
        birthdates=birthdates,
    )


def _scan_text_against_index(
    text: str,
    location: str,
    index: SourceIdentifierIndex,
) -> List[LeakFinding]:
    """Scan text for exact/boundary-aware identifier leaks without returning matched values."""
    findings: List[LeakFinding] = []
    if not text:
        return findings

    categories = (
        ("original_patient_id", index.patient_ids),
        ("ssn", index.ssn_values),
        ("drivers_license", index.drivers_values),
        ("passport", index.passport_values),
        ("address", index.addresses),
        ("full_name", index.full_names),
    )
    for category, values in categories:
        count = 0
        for token in values:
            if len(token) < 6:
                continue
            if token in text:
                # Confirm token boundary to avoid substring collisions
                pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(token)}(?![A-Za-z0-9])")
                if pattern.search(text):
                    count += 1
        if count > 0:
            findings.append(LeakFinding(location=location, category=category, match_count=count))
    return findings


def scan_for_privacy_leaks(
    *,
    conn: duckdb.DuckDBPyConnection,
    index: SourceIdentifierIndex,
    artifact_paths: Iterable[Path],
) -> LeakScanResult:
    """Scan secure_* DuckDB tables and generated JSON/CSV/log artifacts for identifier leaks."""
    locations_scanned: List[str] = []
    findings: List[LeakFinding] = []

    secure_tables = (
        ("secure_patients", ("patient_id",)),
        ("secure_conditions", ("patient_id", "encounter_id", "DESCRIPTION")),
        ("secure_medications", ("patient_id", "payer_id", "encounter_id", "REASONDESCRIPTION")),
        ("secure_observations", ("patient_id", "encounter_id", "VALUE")),
    )

    for tbl, cols_to_check in secure_tables:
        locations_scanned.append(f"duckdb:{tbl}")
        schema_cols = {
            row[0]
            for row in conn.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_name = ?",
                [tbl],
            ).fetchall()
        }
        forbidden_present = schema_cols.intersection(FORBIDDEN_SECURE_COLUMNS)
        if forbidden_present:
            findings.append(
                LeakFinding(
                    location=f"duckdb:{tbl}",
                    category="forbidden_identifier_column",
                    match_count=len(forbidden_present),
                )
            )

        check_cols = [c for c in cols_to_check if c in schema_cols]
        if not check_cols:
            continue

        select_sql = ", ".join(f'"{c}"' for c in check_cols)
        cursor = conn.cursor()
        cursor.execute(f"SELECT {select_sql} FROM {tbl}")
        pid_hits = 0
        ssn_hits = 0
        addr_hits = 0
        while True:
            batch = cursor.fetchmany(25000)
            if not batch:
                break
            for row in batch:
                for val in row:
                    if val is None:
                        continue
                    s = str(val).strip()
                    if not s:
                        continue
                    if s in index.patient_ids:
                        pid_hits += 1
                    if s in index.ssn_values:
                        ssn_hits += 1
                    if s in index.addresses:
                        addr_hits += 1

        if pid_hits:
            findings.append(LeakFinding(location=f"duckdb:{tbl}", category="original_patient_id", match_count=pid_hits))
        if ssn_hits:
            findings.append(LeakFinding(location=f"duckdb:{tbl}", category="ssn", match_count=ssn_hits))
        if addr_hits:
            findings.append(LeakFinding(location=f"duckdb:{tbl}", category="address", match_count=addr_hits))

    for path in artifact_paths:
        if not path.exists() or not path.is_file():
            continue
        loc = f"file:{path.name}"
        locations_scanned.append(loc)
        content = path.read_text(encoding="utf-8", errors="ignore")
        findings.extend(_scan_text_against_index(content, loc, index))

    return LeakScanResult(
        passed=len(findings) == 0,
        locations_scanned=locations_scanned,
        total_findings=sum(f.match_count for f in findings),
        findings=findings,
    )

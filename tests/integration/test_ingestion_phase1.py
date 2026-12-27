"""Phase 1 synthetic ingestion tests (never uses real patient data)."""

import csv
import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.models.dataset_contracts import DATASET_CONTRACTS
from app.services.database import DuckDBManager
from app.services.ingestion import ClinicalIngestionService


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _create_synthetic_dataset(data_dir: Path) -> None:
    """Create a small synthetic dataset with valid and deliberately invalid rows."""
    data_dir.mkdir(parents=True, exist_ok=True)

    # 1. patients.csv: 2 valid, 1 missing BIRTHDATE, 1 impossible date
    with (data_dir / "patients.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DATASET_CONTRACTS[0].required_columns)
        # Valid patient 1 (blank DEATHDATE allowed)
        w.writerow([
            "SYNTH-P-001", "1980-05-15", "", "000-00-0001", "D1", "P1", "Mr.",
            "Alex", "TestOne", "", "", "M", "white", "nonhispanic", "M",
            "Boston", "100 Main St", "Boston", "MA", "Suffolk", "02101",
            "42.36", "-71.05", "1000.0", "500.0",
        ])
        # Valid patient 2
        w.writerow([
            "SYNTH-P-002", "1975-11-20", "2024-01-10", "000-00-0002", "D2", "P2", "Ms.",
            "Jamie", "TestTwo", "", "", "S", "asian", "nonhispanic", "F",
            "Cambridge", "200 Oak St", "Cambridge", "MA", "Middlesex", "02139",
            "42.37", "-71.10", "2000.0", "800.0",
        ])
        # Invalid: missing BIRTHDATE
        w.writerow([
            "SYNTH-P-MISS", "", "", "000-00-0003", "", "", "",
            "Missing", "Birth", "", "", "", "", "", "",
            "", "300 Pine St", "", "", "", "", "", "", "", "",
        ])
        # Invalid: impossible date 2020-02-30
        w.writerow([
            "SYNTH-P-BADDATE", "2020-02-30", "", "000-00-0004", "", "", "",
            "Bad", "Date", "", "", "", "", "", "",
            "", "400 Elm St", "", "", "", "", "", "", "", "",
        ])

    # 2. conditions.csv: 1 valid (blank STOP allowed), 1 unknown patient, 1 malformed row
    with (data_dir / "conditions.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DATASET_CONTRACTS[1].required_columns)
        w.writerow(["2021-03-01", "", "SYNTH-P-001", "ENC-1", "44054006", "Diabetes"])
        w.writerow(["2021-03-05", "2021-04-01", "UNKNOWN-P-999", "ENC-2", "44054006", "Diabetes"])
        f.write("2021-03-05,2021-04-01,SYNTH-P-001\n")  # malformed: only 3 columns

    # 3. medications.csv: 1 valid (blank STOP allowed), 1 invalid date
    with (data_dir / "medications.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DATASET_CONTRACTS[2].required_columns)
        w.writerow([
            "2021-03-10T08:30:00Z", "", "SYNTH-P-001", "PAY-1", "ENC-1",
            "860975", "Metformin", "10.0", "5.0", "1", "10.0", "", "",
        ])
        w.writerow([
            "2021-13-45T08:30:00Z", "", "SYNTH-P-002", "PAY-1", "ENC-2",
            "860975", "Metformin", "10.0", "5.0", "1", "10.0", "", "",
        ])

    # 4. observations.csv: 1 valid (blank UNITS allowed), 1 missing VALUE
    with (data_dir / "observations.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DATASET_CONTRACTS[3].required_columns)
        w.writerow([
            "2021-06-01T09:00:00Z", "SYNTH-P-001", "ENC-1", "4548-4",
            "Hemoglobin A1c", "6.4", "%", "numeric",
        ])
        w.writerow([
            "2021-06-01T09:00:00Z", "SYNTH-P-002", "ENC-2", "4548-4",
            "Hemoglobin A1c", "", "%", "numeric",
        ])


def test_phase1_ingestion_end_to_end_and_idempotency(tmp_path: Path) -> None:
    data_dir = tmp_path / "synthetic_data"
    reports_dir = tmp_path / "reports"
    duckdb_path = tmp_path / "processed" / "test_cliniq.duckdb"
    _create_synthetic_dataset(data_dir)

    before_hashes = {
        p.name: _sha256(p) for p in data_dir.glob("*.csv")
    }

    service = ClinicalIngestionService(
        duckdb_path=duckdb_path,
        reports_dir=reports_dir,
        chunk_size=2,
    )
    report1 = service.run_ingestion(data_dir)

    assert report1.status == "completed"
    assert report1.totals == {
        "total_input_rows": 11,
        "accepted_rows": 5,
        "rejected_rows": 6,
    }
    assert report1.rejection_categories == {
        "missing_required_field": 2,
        "invalid_date": 2,
        "unknown_patient": 1,
        "malformed_row": 1,
    }

    # Verify per-file accounting invariant
    for fm in report1.files:
        assert fm.total_input_rows == fm.accepted_rows + fm.rejected_rows

    # Verify DuckDB accepted counts
    db_mgr = DuckDBManager(duckdb_path)
    counts = db_mgr.get_accepted_table_counts()
    assert counts == {
        "patients": 2,
        "conditions": 1,
        "medications": 1,
        "observations": 1,
    }

    # Verify rejection log contains zero PII / patient IDs / names / addresses
    rejected_csv = (reports_dir / "rejected_rows.csv").read_text(encoding="utf-8")
    for sensitive_token in (
        "SYNTH-P-001",
        "SYNTH-P-MISS",
        "SYNTH-P-BADDATE",
        "UNKNOWN-P-999",
        "TestOne",
        "100 Main St",
        "2020-02-30",
    ):
        assert sensitive_token not in rejected_csv

    # Verify report JSON exists and matches
    report_json = json.loads((reports_dir / "ingestion_report.json").read_text(encoding="utf-8"))
    assert report_json["status"] == "completed"
    assert report_json["totals"]["accepted_rows"] == 5

    # Repeated execution must not duplicate rows
    report2 = service.run_ingestion(data_dir)
    assert report2.status == "completed"
    assert db_mgr.get_accepted_table_counts() == counts

    # Original CSV files remain completely unchanged
    after_hashes = {
        p.name: _sha256(p) for p in data_dir.glob("*.csv")
    }
    assert before_hashes == after_hashes


def test_phase1_ingestion_api_endpoints(tmp_path: Path, monkeypatch) -> None:
    data_dir = tmp_path / "synthetic_data"
    reports_dir = tmp_path / "reports"
    duckdb_path = tmp_path / "processed" / "api_cliniq.duckdb"
    _create_synthetic_dataset(data_dir)

    service = ClinicalIngestionService(
        duckdb_path=duckdb_path,
        reports_dir=reports_dir,
        chunk_size=10,
    )
    service.run_ingestion(data_dir)

    from app.core import config as config_mod

    monkeypatch.setattr(config_mod.get_settings(), "reports_dir", str(reports_dir))
    monkeypatch.setattr(config_mod.get_settings(), "duckdb_path", str(duckdb_path))

    with TestClient(app) as client:
        status_resp = client.get("/api/v1/ingestion/status")
        report_resp = client.get("/api/v1/ingestion/report")
        files_resp = client.get("/api/v1/ingestion/files")

    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "completed"
    assert status_resp.json()["progress_percentage"] == 100.0

    assert report_resp.status_code == 200
    assert report_resp.json()["totals"]["accepted_rows"] == 5

    assert files_resp.status_code == 200
    assert files_resp.json()["report_available"] is True
    assert files_resp.json()["duckdb_accepted_counts"]["patients"] == 2

"""Integration tests for Phase 2 normalization pipeline, DuckDB storage, and APIs."""

import csv
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.models.dataset_contracts import DATASET_CONTRACTS
from app.services.database import DuckDBManager
from app.services.ingestion import ClinicalIngestionService
from app.services.normalization import ClinicalNormalizationService


def _create_phase2_synthetic_dataset(data_dir: Path) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)

    with (data_dir / "patients.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DATASET_CONTRACTS[0].required_columns)
        w.writerow([
            "SYNTH-N-001", "1980-04-12", "", "000-00-0001", "D1", "P1", "Mr.",
            "Alex", "NormOne", "", "", "M", "white", "nonhispanic", "M",
            "Boston", "100 Main St", "Boston", "MA", "Suffolk", "02101",
            "42.36", "-71.05", "1000.0", "500.0",
        ])

    with (data_dir / "conditions.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DATASET_CONTRACTS[1].required_columns)
        # Valid ongoing condition (blank STOP)
        w.writerow(["2021-03-01", "", "SYNTH-N-001", "ENC-1", "44054006", "Diabetes"])
        # Exact duplicate of above
        w.writerow(["2021-03-01", "", "SYNTH-N-001", "ENC-1", "44054006", "Diabetes"])

    with (data_dir / "medications.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DATASET_CONTRACTS[2].required_columns)
        # Metformin timestamp -> date extraction
        w.writerow([
            "2021-03-10T23:45:00Z", "", "SYNTH-N-001", "PAY-1", "ENC-1",
            "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
            "10.0", "5.0", "1", "10.0", "", "",
        ])
        # Combination drug
        w.writerow([
            "2021-04-01T10:00:00Z", "2021-04-10T10:00:00Z", "SYNTH-N-001", "PAY-1", "ENC-2",
            "562251", "Amoxicillin 250 MG / Clavulanate 125 MG Oral Tablet",
            "20.0", "10.0", "1", "20.0", "", "",
        ])
        # Unresolved drug
        w.writerow([
            "2021-05-01T10:00:00Z", "", "SYNTH-N-001", "PAY-1", "ENC-3",
            "UNKN-99", "Experimental Compound X",
            "0.0", "0.0", "1", "0.0", "", "",
        ])

    with (data_dir / "observations.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DATASET_CONTRACTS[3].required_columns)
        # HbA1c in %
        w.writerow(["2021-06-01T09:00:00Z", "SYNTH-N-001", "ENC-1", "4548-4", "HbA1c", "6.2", "%", "numeric"])
        # HbA1c in mmol/mol -> converted to %
        w.writerow(["2021-07-01T09:00:00Z", "SYNTH-N-001", "ENC-2", "4548-4", "HbA1c", "48", "mmol/mol", "numeric"])
        # Exact duplicate of mmol/mol row
        w.writerow(["2021-07-01T09:00:00Z", "SYNTH-N-001", "ENC-2", "4548-4", "HbA1c", "48", "mmol/mol", "numeric"])
        # Legitimate repeated observation (different value on same day)
        w.writerow(["2021-07-01T09:00:00Z", "SYNTH-N-001", "ENC-2", "4548-4", "HbA1c", "6.9", "%", "numeric"])
        # Unknown unit -> rejected during normalization
        w.writerow(["2021-08-01T09:00:00Z", "SYNTH-N-001", "ENC-3", "4548-4", "HbA1c", "120", "mg/dL", "numeric"])
        # Text observation with blank unit -> preserved
        w.writerow(["2021-08-01T09:00:00Z", "SYNTH-N-001", "ENC-3", "72166-2", "Smoking", "Never smoker", "", "text"])


def test_phase2_normalization_end_to_end_and_idempotency(tmp_path: Path, monkeypatch) -> None:
    data_dir = tmp_path / "data"
    reports_dir = tmp_path / "reports"
    duckdb_path = tmp_path / "processed" / "phase2.duckdb"
    _create_phase2_synthetic_dataset(data_dir)

    ing = ClinicalIngestionService(duckdb_path=duckdb_path, reports_dir=reports_dir)
    ing_report = ing.run_ingestion(data_dir)
    assert ing_report.status == "completed"
    assert ing_report.totals["accepted_rows"] == 12

    norm = ClinicalNormalizationService(duckdb_path=duckdb_path, reports_dir=reports_dir, chunk_size=3)
    norm_report = norm.run_normalization(source_dataset="synthetic")
    assert norm_report.status == "completed"

    # Accounting: 12 input = 9 retained + 2 exact duplicates + 1 invalid unit
    assert norm_report.totals["input_accepted_rows"] == 12
    assert norm_report.totals["normalized_retained_rows"] == 9
    assert norm_report.totals["duplicate_rows_removed"] == 2
    assert norm_report.totals["invalid_rows_rejected"] == 1
    assert norm_report.totals["unit_conversions_count"] == 1
    assert norm_report.totals["unknown_units_rejected"] == 1
    assert norm_report.totals["medications_mapped_rxnorm"] == 2
    assert norm_report.totals["medications_unresolved"] == 1
    assert norm_report.totals["combination_medications_count"] == 1

    for fm in norm_report.files:
        assert fm.input_accepted_rows == (
            fm.normalized_retained_rows + fm.duplicate_rows_removed + fm.invalid_rows_rejected
        )

    db_mgr = DuckDBManager(duckdb_path)
    raw_counts = db_mgr.get_accepted_table_counts()
    norm_counts = db_mgr.get_normalized_table_counts()
    assert raw_counts == {"patients": 1, "conditions": 2, "medications": 3, "observations": 6}
    assert norm_counts == {"patients": 1, "conditions": 1, "medications": 3, "observations": 4}

    # Verify audit CSV contains zero PII
    audit_csv = (reports_dir / "normalization_audit.csv").read_text(encoding="utf-8")
    for pii in ("SYNTH-N-001", "NormOne", "100 Main St", "1980-04-12"):
        assert pii not in audit_csv

    # Verify idempotent rerun
    norm_report_2 = norm.run_normalization(source_dataset="synthetic")
    assert norm_report_2.status == "completed"
    assert db_mgr.get_normalized_table_counts() == norm_counts

    # Verify Phase 2 API endpoints
    from app.core import config as config_mod

    monkeypatch.setattr(config_mod.get_settings(), "reports_dir", str(reports_dir))
    monkeypatch.setattr(config_mod.get_settings(), "duckdb_path", str(duckdb_path))

    with TestClient(app) as client:
        s = client.get("/api/v1/normalization/status")
        r = client.get("/api/v1/normalization/report")
        q = client.get("/api/v1/normalization/quality")

    assert s.status_code == 200
    assert s.json()["status"] == "completed"
    assert r.status_code == 200
    assert r.json()["totals"]["normalized_retained_rows"] == 9
    assert q.status_code == 200
    assert "completeness" in q.json()["formulas"]
    assert q.json()["duckdb_normalized_counts"] == norm_counts

"""Integration tests for Phase 3 Privacy Shield, leak detection, and research invariance."""

import csv
import json
from pathlib import Path

import duckdb
from fastapi.testclient import TestClient

from app.main import app
from app.models.dataset_contracts import DATASET_CONTRACTS
from app.services.database import DuckDBManager
from app.services.ingestion import ClinicalIngestionService
from app.services.normalization import ClinicalNormalizationService
from app.services.privacy import PrivacyShieldService, scan_for_privacy_leaks
from app.services.privacy.leak_detector import build_identifier_index_from_norm_patients

TEST_SECRET = "synthetic-test-hmac-secret-9988776655"


def _create_phase3_synthetic_dataset(data_dir: Path) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)

    with (data_dir / "patients.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DATASET_CONTRACTS[0].required_columns)
        # Patient 1: qualifies (age >= 18, Diabetes, Metformin, later HbA1c > 5.7)
        w.writerow([
            "SYNTH-P3-001", "1980-03-01", "", "999-01-0001", "DRV-111", "PSP-111", "Mr.",
            "Alice", "AlphaPerson", "", "", "M", "white", "nonhispanic", "F",
            "Boston", "742 Evergreen Terrace", "Boston", "MA", "Suffolk", "02101",
            "42.36", "-71.05", "1000.0", "500.0",
        ])
        # Patient 2: over 90 at metformin, Diabetes, same-day HbA1c only (does NOT qualify)
        w.writerow([
            "SYNTH-P3-002", "1925-01-01", "2023-05-01", "999-02-0002", "DRV-222", "PSP-222", "Ms.",
            "Bob", "BetaPerson", "", "", "S", "asian", "nonhispanic", "M",
            "Cambridge", "888 River Road", "Cambridge", "MA", "Middlesex", "02139",
            "42.37", "-71.10", "2000.0", "800.0",
        ])

    with (data_dir / "conditions.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DATASET_CONTRACTS[1].required_columns)
        w.writerow(["2020-01-10", "", "SYNTH-P3-001", "ENC-101", "44054006", "Diabetes"])
        w.writerow(["2020-02-10", "", "SYNTH-P3-002", "ENC-201", "44054006", "Diabetes"])

    with (data_dir / "medications.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DATASET_CONTRACTS[2].required_columns)
        w.writerow([
            "2021-03-10T08:00:00Z", "", "SYNTH-P3-001", "PAY-101", "ENC-101",
            "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
            "10.0", "5.0", "1", "10.0", "", "",
        ])
        w.writerow([
            "2021-04-01T08:00:00Z", "", "SYNTH-P3-002", "PAY-101", "ENC-201",
            "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
            "10.0", "5.0", "1", "10.0", "", "",
        ])

    with (data_dir / "observations.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(DATASET_CONTRACTS[3].required_columns)
        # Patient 1: HbA1c > 5.7 on later day
        w.writerow(["2021-06-01T09:00:00Z", "SYNTH-P3-001", "ENC-102", "4548-4", "HbA1c", "6.8", "%", "numeric"])
        # Patient 2: HbA1c > 5.7 on SAME day as metformin (must NOT count as later day)
        w.writerow(["2021-04-01T15:00:00Z", "SYNTH-P3-002", "ENC-201", "4548-4", "HbA1c", "7.1", "%", "numeric"])


def test_phase3_privacy_end_to_end_and_invariance(tmp_path: Path, monkeypatch) -> None:
    data_dir = tmp_path / "data"
    reports_dir = tmp_path / "reports"
    duckdb_path = tmp_path / "processed" / "phase3.duckdb"
    _create_phase3_synthetic_dataset(data_dir)

    assert ClinicalIngestionService(duckdb_path, reports_dir).run_ingestion(data_dir).status == "completed"
    assert ClinicalNormalizationService(duckdb_path, reports_dir).run_normalization("synth").status == "completed"

    priv = PrivacyShieldService(
        duckdb_path=duckdb_path,
        reports_dir=reports_dir,
        hmac_secret=TEST_SECRET,
        chunk_size=2,
    )
    report1 = priv.run_privacy_shield()
    assert report1.status == "completed"
    assert report1.pseudonymized_patients == 2
    assert report1.ages_calculated_count == 2
    assert report1.ages_capped_at_90_count == 1
    assert report1.birth_dates_removed_count == 2
    assert report1.leak_scan["passed"] is True
    assert report1.validation_checks["research_answer_invariance"] is True

    # Verify DuckDB secure_* contents directly
    conn = duckdb.connect(str(duckdb_path), read_only=True)
    try:
        sec_cols = {
            r[0]
            for r in conn.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_name = 'secure_patients'"
            ).fetchall()
        }
        for forbidden in ("Id", "BIRTHDATE", "FIRST", "LAST", "ADDRESS", "SSN"):
            assert forbidden not in sec_cols

        # Cross-table pseudonym consistency & clinical code preservation
        p_ids = {r[0] for r in conn.execute("SELECT patient_id FROM secure_patients").fetchall()}
        c_pids = {r[0] for r in conn.execute("SELECT patient_id FROM secure_conditions").fetchall()}
        m_pids = {r[0] for r in conn.execute("SELECT patient_id FROM secure_medications").fetchall()}
        o_pids = {r[0] for r in conn.execute("SELECT patient_id FROM secure_observations").fetchall()}
        assert p_ids == c_pids == m_pids == o_pids
        assert "SYNTH-P3-001" not in p_ids

        # Clinical codes preserved
        codes = {r[0] for r in conn.execute("SELECT CODE FROM secure_conditions").fetchall()}
        assert codes == {"44054006"}

        # Age cap <= 90
        ages = sorted(r[0] for r in conn.execute("SELECT age_at_first_metformin FROM secure_patients").fetchall())
        assert ages == [41, 90]
    finally:
        conn.close()

    # Verify privacy_report.json contains no identifiers or secret
    report_text = (reports_dir / "privacy_report.json").read_text(encoding="utf-8")
    for sensitive in ("SYNTH-P3-001", "Alice", "AlphaPerson", "742 Evergreen Terrace", "999-01-0001", TEST_SECRET):
        assert sensitive not in report_text

    # Deterministic rerun produces identical secure_patients IDs and counts
    report2 = priv.run_privacy_shield()
    assert report2.status == "completed"
    assert DuckDBManager(duckdb_path).get_secure_table_counts() == report1.table_counts

    # Test API status/report endpoints
    from app.core import config as config_mod

    monkeypatch.setattr(config_mod.get_settings(), "reports_dir", str(reports_dir))
    with TestClient(app) as client:
        s = client.get("/api/v1/privacy/status")
        r = client.get("/api/v1/privacy/report")
    assert s.status_code == 200
    assert s.json()["leak_scan_passed"] is True
    assert r.status_code == 200
    assert r.json()["pseudonymized_patients"] == 2


def test_leak_detector_catches_leaked_identifier_without_exposing_value(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    reports_dir = tmp_path / "reports"
    duckdb_path = tmp_path / "processed" / "leak.duckdb"
    _create_phase3_synthetic_dataset(data_dir)

    ClinicalIngestionService(duckdb_path, reports_dir).run_ingestion(data_dir)
    ClinicalNormalizationService(duckdb_path, reports_dir).run_normalization("synth")
    PrivacyShieldService(duckdb_path, reports_dir, hmac_secret=TEST_SECRET).run_privacy_shield()

    leaked_file = reports_dir / "accidental_export.csv"
    leaked_file.write_text("patient_ref,note\nSYNTH-P3-001,leaked\n", encoding="utf-8")

    conn = duckdb.connect(str(duckdb_path), read_only=True)
    try:
        idx = build_identifier_index_from_norm_patients(conn)
        result = scan_for_privacy_leaks(
            conn=conn,
            index=idx,
            artifact_paths=[leaked_file],
        )
    finally:
        conn.close()

    assert result.passed is False
    assert result.total_findings >= 1
    serialized = json.dumps(result.to_dict())
    assert "SYNTH-P3-001" not in serialized

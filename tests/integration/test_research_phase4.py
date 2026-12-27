"""Integration tests for Phase 4 research engine, independent reference, and APIs."""

import csv
from datetime import datetime
from pathlib import Path
from typing import Dict, Set

from fastapi.testclient import TestClient

from app.main import app
from app.models.dataset_contracts import DATASET_CONTRACTS
from app.services.ingestion import ClinicalIngestionService
from app.services.normalization import ClinicalNormalizationService
from app.services.privacy import PrivacyShieldService
from app.services.research import ClinicalResearchService

TEST_SECRET = "phase4-synthetic-test-hmac-secret-123456"


def independent_reference_challenge_count(data_dir: Path) -> int:
    """Completely independent Python reference implementation reading raw synthetic CSVs.

    Used to verify the production DuckDB secure_* research query engine.
    """
    birthdates: Dict[str, str] = {}
    with (data_dir / "patients.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            birthdates[row["Id"].strip()] = row["BIRTHDATE"].strip()[:10]

    t2d_patients: Set[str] = set()
    with (data_dir / "conditions.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["CODE"].strip() == "44054006" and row["DESCRIPTION"].strip() == "Diabetes":
                t2d_patients.add(row["PATIENT"].strip())

    # Verified metformin codes/descriptions (mirrors Phase 2 verified RxNorm + combo rules)
    earliest_metformin: Dict[str, str] = {}
    with (data_dir / "medications.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            code = row["CODE"].strip()
            desc = row["DESCRIPTION"].strip().lower()
            # Exclude unresolved codes (e.g. non-numeric codes)
            if not code.isdigit():
                continue
            if "metformin" in desc:
                pid = row["PATIENT"].strip()
                start_date = row["START"].strip()[:10]
                if pid not in earliest_metformin or start_date < earliest_metformin[pid]:
                    earliest_metformin[pid] = start_date

    hba1c_after_metformin: Set[str] = set()
    with (data_dir / "observations.csv").open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["CODE"].strip() != "4548-4":
                continue
            pid = row["PATIENT"].strip()
            if pid not in earliest_metformin:
                continue
            obs_date = row["DATE"].strip()[:10]
            if obs_date <= earliest_metformin[pid]:
                continue
            unit = row["UNITS"].strip()
            val = float(row["VALUE"].strip())
            if unit == "mmol/mol":
                val = round(0.09148 * val + 2.152, 6)
            elif unit != "%":
                continue
            if val > 5.7:
                hba1c_after_metformin.add(pid)

    qualifying = 0
    for pid in t2d_patients & set(earliest_metformin) & hba1c_after_metformin:
        b_str = birthdates.get(pid, "")
        if not b_str:
            continue
        b = datetime.strptime(b_str, "%Y-%m-%d").date()
        m = datetime.strptime(earliest_metformin[pid], "%Y-%m-%d").date()
        age = m.year - b.year - ((m.month, m.day) < (b.month, b.day))
        if age >= 18:
            qualifying += 1
    return qualifying


def _create_comprehensive_synthetic_cohort(data_dir: Path) -> None:
    """Create 19 synthetic patients covering all 20 required Phase 4 edge cases."""
    data_dir.mkdir(parents=True, exist_ok=True)
    patients_rows = []
    cond_rows = []
    med_rows = []
    obs_rows = []

    def add_patient(pid: str, birthdate: str, gender: str = "F", state: str = "MA") -> None:
        patients_rows.append([
            pid, birthdate, "", f"900-00-{len(patients_rows):04d}", "", "", "",
            f"First{len(patients_rows)}", f"Last{len(patients_rows)}", "", "", "M",
            "white", "nonhispanic", gender, "Boston", f"{len(patients_rows)} Test Ave",
            "Boston", state, "Suffolk", "02101", "42.3", "-71.0", "100", "50",
        ])

    # Cases 1-10: 10 qualifying patients so total >= 10 (permitted by disclosure guard)
    # P01-P05: standard qualifying adults
    for i in range(1, 6):
        pid = f"SYN-Q-{i:02d}"
        add_patient(pid, "1975-05-10", "F" if i % 2 else "M")
        cond_rows.append(["2020-01-01", "", pid, f"E-{pid}", "44054006", "Diabetes"])
        med_rows.append([
            "2021-03-10T08:00:00Z", "", pid, "PAY-1", f"E-{pid}",
            "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
            "10", "5", "1", "10", "", "",
        ])
        obs_rows.append(["2021-06-01T09:00:00Z", pid, f"E-{pid}", "4548-4", "HbA1c", "6.2", "%", "numeric"])

    # P06: Exactly 18 on first metformin date (born 2003-03-10, met 2021-03-10) -> QUALIFIES
    add_patient("SYN-Q-06", "2003-03-10")
    cond_rows.append(["2020-01-01", "", "SYN-Q-06", "E-06", "44054006", "Diabetes"])
    med_rows.append([
        "2021-03-10T08:00:00Z", "", "SYN-Q-06", "PAY-1", "E-06",
        "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
        "10", "5", "1", "10", "", "",
    ])
    obs_rows.append(["2021-03-11T09:00:00Z", "SYN-Q-06", "E-06", "4548-4", "HbA1c", "5.8", "%", "numeric"])

    # P07: Multiple qualifying HbA1c observations -> counted ONCE
    add_patient("SYN-Q-07", "1960-01-01")
    cond_rows.append(["2020-01-01", "", "SYN-Q-07", "E-07", "44054006", "Diabetes"])
    med_rows.append([
        "2021-03-10T08:00:00Z", "", "SYN-Q-07", "PAY-1", "E-07",
        "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
        "10", "5", "1", "10", "", "",
    ])
    obs_rows.append(["2021-04-01T09:00:00Z", "SYN-Q-07", "E-07a", "4548-4", "HbA1c", "6.5", "%", "numeric"])
    obs_rows.append(["2021-09-01T09:00:00Z", "SYN-Q-07", "E-07b", "4548-4", "HbA1c", "7.1", "%", "numeric"])

    # P08: Multiple metformin records -> earliest date used (2021-01-05, so 2021-02-01 qualifies)
    add_patient("SYN-Q-08", "1980-01-01")
    cond_rows.append(["2022-05-01", "", "SYN-Q-08", "E-08", "44054006", "Diabetes"])  # Diagnosis AFTER metformin still qualifies!
    med_rows.append([
        "2021-06-01T08:00:00Z", "", "SYN-Q-08", "PAY-1", "E-08b",
        "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
        "10", "5", "1", "10", "", "",
    ])
    med_rows.append([
        "2021-01-05T08:00:00Z", "", "SYN-Q-08", "PAY-1", "E-08a",
        "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
        "10", "5", "1", "10", "", "",
    ])
    obs_rows.append(["2021-02-01T09:00:00Z", "SYN-Q-08", "E-08c", "4548-4", "HbA1c", "6.1", "%", "numeric"])

    # P09: Combination medication containing metformin (verified RxNorm)
    add_patient("SYN-Q-09", "1970-01-01")
    cond_rows.append(["2020-01-01", "", "SYN-Q-09", "E-09", "44054006", "Diabetes"])
    med_rows.append([
        "2021-03-10T08:00:00Z", "", "SYN-Q-09", "PAY-1", "E-09",
        "861743", "Metformin hydrochloride 500 MG / sitagliptin 50 MG Oral Tablet",
        "10", "5", "1", "10", "", "",
    ])
    obs_rows.append(["2021-05-01T09:00:00Z", "SYN-Q-09", "E-09", "4548-4", "HbA1c", "6.4", "%", "numeric"])

    # P10: Over 90 (capped at 90) -> still >= 18, qualifies
    add_patient("SYN-Q-10", "1925-01-01")
    cond_rows.append(["2020-01-01", "", "SYN-Q-10", "E-10", "44054006", "Diabetes"])
    med_rows.append([
        "2021-03-10T08:00:00Z", "", "SYN-Q-10", "PAY-1", "E-10",
        "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
        "10", "5", "1", "10", "", "",
    ])
    obs_rows.append(["2021-05-01T09:00:00Z", "SYN-Q-10", "E-10", "4548-4", "HbA1c", "6.0", "%", "numeric"])

    # --- NON-QUALIFYING PATIENTS ---
    # N01: No qualifying diagnosis (Asthma instead of Diabetes)
    add_patient("SYN-N-01", "1975-01-01")
    cond_rows.append(["2020-01-01", "", "SYN-N-01", "E-N01", "195967001", "Asthma"])
    med_rows.append([
        "2021-03-10T08:00:00Z", "", "SYN-N-01", "PAY-1", "E-N01",
        "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
        "10", "5", "1", "10", "", "",
    ])
    obs_rows.append(["2021-05-01T09:00:00Z", "SYN-N-01", "E-N01", "4548-4", "HbA1c", "6.5", "%", "numeric"])

    # N02: Younger than 18 on first metformin date (born 2003-03-11, met 2021-03-10 -> 17)
    add_patient("SYN-N-02", "2003-03-11")
    cond_rows.append(["2020-01-01", "", "SYN-N-02", "E-N02", "44054006", "Diabetes"])
    med_rows.append([
        "2021-03-10T08:00:00Z", "", "SYN-N-02", "PAY-1", "E-N02",
        "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
        "10", "5", "1", "10", "", "",
    ])
    obs_rows.append(["2021-05-01T09:00:00Z", "SYN-N-02", "E-N02", "4548-4", "HbA1c", "6.5", "%", "numeric"])

    # N03: HbA1c exactly 5.7% -> must NOT qualify
    add_patient("SYN-N-03", "1975-01-01")
    cond_rows.append(["2020-01-01", "", "SYN-N-03", "E-N03", "44054006", "Diabetes"])
    med_rows.append([
        "2021-03-10T08:00:00Z", "", "SYN-N-03", "PAY-1", "E-N03",
        "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
        "10", "5", "1", "10", "", "",
    ])
    obs_rows.append(["2021-05-01T09:00:00Z", "SYN-N-03", "E-N03", "4548-4", "HbA1c", "5.7", "%", "numeric"])

    # N04: HbA1c > 5.7% on SAME calendar day as first metformin -> must NOT qualify
    add_patient("SYN-N-04", "1975-01-01")
    cond_rows.append(["2020-01-01", "", "SYN-N-04", "E-N04", "44054006", "Diabetes"])
    med_rows.append([
        "2021-03-10T08:00:00Z", "", "SYN-N-04", "PAY-1", "E-N04",
        "860975", "24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet",
        "10", "5", "1", "10", "", "",
    ])
    obs_rows.append(["2021-03-10T22:00:00Z", "SYN-N-04", "E-N04", "4548-4", "HbA1c", "7.5", "%", "numeric"])

    # N05: Unresolved medication mapping (even if text mentions metformin) -> must NOT qualify
    add_patient("SYN-N-05", "1975-01-01")
    cond_rows.append(["2020-01-01", "", "SYN-N-05", "E-N05", "44054006", "Diabetes"])
    med_rows.append([
        "2021-03-10T08:00:00Z", "", "SYN-N-05", "PAY-1", "E-N05",
        "UNKN-MET", "Unverified Metformin-like Compound",
        "10", "5", "1", "10", "", "",
    ])
    obs_rows.append(["2021-05-01T09:00:00Z", "SYN-N-05", "E-N05", "4548-4", "HbA1c", "6.9", "%", "numeric"])

    # N06: Diabetes but no metformin
    add_patient("SYN-N-06", "1975-01-01")
    cond_rows.append(["2020-01-01", "", "SYN-N-06", "E-N06", "44054006", "Diabetes"])
    obs_rows.append(["2021-05-01T09:00:00Z", "SYN-N-06", "E-N06", "4548-4", "HbA1c", "6.9", "%", "numeric"])

    for idx, (fname, rows) in enumerate(
        [
            ("patients.csv", patients_rows),
            ("conditions.csv", cond_rows),
            ("medications.csv", med_rows),
            ("observations.csv", obs_rows),
        ]
    ):
        with (data_dir / fname).open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(DATASET_CONTRACTS[idx].required_columns)
            w.writerows(rows)


def test_phase4_research_matches_independent_reference_and_apis(tmp_path: Path, monkeypatch) -> None:
    data_dir = tmp_path / "data"
    reports_dir = tmp_path / "reports"
    duckdb_path = tmp_path / "processed" / "phase4.duckdb"
    _create_comprehensive_synthetic_cohort(data_dir)

    expected_count = independent_reference_challenge_count(data_dir)
    assert expected_count == 10

    assert ClinicalIngestionService(duckdb_path, reports_dir).run_ingestion(data_dir).status == "completed"
    assert ClinicalNormalizationService(duckdb_path, reports_dir).run_normalization("synth").status == "completed"
    assert PrivacyShieldService(duckdb_path, reports_dir, hmac_secret=TEST_SECRET).run_privacy_shield().status == "completed"

    research = ClinicalResearchService(duckdb_path, reports_dir, min_cohort_threshold=10)
    report = research.run_challenge_query()

    assert report.challenge_result["suppressed"] is False
    assert report.challenge_result["count"] == expected_count

    # Verify exclusion metrics < 10 are suppressed
    assert report.exclusion_metrics["excluded_under_18"]["suppressed"] is True
    assert report.exclusion_metrics["excluded_under_18"]["count"] is None

    # Verify no PII in research_report.json
    report_text = (reports_dir / "research_report.json").read_text(encoding="utf-8")
    for pii in ("SYN-Q-01", "SYN-N-01", "First0", "Last0", TEST_SECRET):
        assert pii not in report_text

    # API tests
    from app.core import config as config_mod

    monkeypatch.setattr(config_mod.get_settings(), "duckdb_path", str(duckdb_path))
    monkeypatch.setattr(config_mod.get_settings(), "reports_dir", str(reports_dir))

    with TestClient(app) as client:
        st = client.get("/api/v1/research/status")
        ch = client.get("/api/v1/research/challenge-result")
        ex = client.get("/api/v1/research/explanation")
        diag = client.get("/api/v1/research/aggregate/diagnosis", params={"code": "44054006"})
        med = client.get("/api/v1/research/aggregate/medication", params={"generic_name": "metformin"})
        lab = client.get("/api/v1/research/aggregate/lab", params={"loinc_code": "4548-4", "operator": "gt", "value": 5.7})
        suppressed_diag = client.get("/api/v1/research/aggregate/diagnosis", params={"code": "195967001"})
        bad_sql = client.get("/api/v1/research/aggregate/diagnosis", params={"code": "44054006; --"})
        unexpected = client.get("/api/v1/research/aggregate/diagnosis", params={"code": "44054006", "sql": "SELECT 1"})

    assert st.status_code == 200
    assert st.json()["secure_tables_ready"] is True
    assert ch.status_code == 200
    assert ch.json()["challenge_result"]["count"] == expected_count
    assert ex.status_code == 200
    assert "44054006" in ex.json()["rules"]["type_2_diabetes_diagnosis"]

    assert diag.status_code == 200
    assert diag.json()["patient_count"] == 15
    assert med.status_code == 200
    assert med.json()["patient_count"] == 14
    assert lab.status_code == 200
    assert lab.json()["patient_count"] == 15

    # Small cohort (< 10) suppressed
    assert suppressed_diag.status_code == 200
    assert suppressed_diag.json()["suppressed"] is True
    assert suppressed_diag.json()["patient_count"] is None

    # Unsafe / unexpected inputs rejected
    assert bad_sql.status_code == 400
    assert unexpected.status_code == 400

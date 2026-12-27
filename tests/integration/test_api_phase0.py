"""Integration tests for Phase 0 FastAPI endpoints and root CLI."""

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app
from app.models.dataset_contracts import DATASET_CONTRACTS
import run as root_cli


def test_health_endpoint_returns_phase0_metadata() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["app_name"] == "HEALTH KAVACH AI"
    assert payload["phase"] == 0
    assert "duckdb" in payload["dependencies"]
    assert "fastapi" in payload["dependencies"]


def test_system_architecture_endpoint_returns_eight_layers() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/system/architecture")
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["layers"]) == 8
    assert payload["required_dataset_files"] == [
        "patients.csv",
        "conditions.csv",
        "medications.csv",
        "observations.csv",
    ]
    assert payload["security_controls"]["ingestion_active"] is False
    assert payload["security_controls"]["pseudonymization_active"] is False


def test_root_cli_validates_schema_folder(tmp_path: Path) -> None:
    for contract in DATASET_CONTRACTS:
        (tmp_path / contract.filename).write_text(
            ",".join(contract.required_columns) + "\n",
            encoding="utf-8",
        )
    assert root_cli.main(["--data", str(tmp_path), "--validate-only"]) == 0
    assert root_cli.main(["--data", str(tmp_path / "missing"), "--validate-only"]) == 1

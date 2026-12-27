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


def test_spa_routes_do_not_swallow_missing_api_endpoints(tmp_path: Path, monkeypatch) -> None:
    from app.core.config import get_settings
    from app.main import create_app

    dist_dir = tmp_path / "dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text("<html><body>HEALTH KAVACH AI</body></html>", encoding="utf-8")
    (assets_dir / "app.js").write_text("console.log('ok');", encoding="utf-8")

    monkeypatch.setenv("FRONTEND_DIST_DIR", str(dist_dir))
    get_settings.cache_clear()
    try:
        spa_app = create_app()
        with TestClient(spa_app) as client:
            missing_api = client.get("/api/v1/does-not-exist")
            assert missing_api.status_code == 404
            assert missing_api.json()["detail"] == "Not Found"

            root_res = client.get("/")
            assert root_res.status_code == 200
            assert "HEALTH KAVACH AI" in root_res.text

            spa_route = client.get("/pipeline")
            assert spa_route.status_code == 200
            assert "HEALTH KAVACH AI" in spa_route.text

            asset_res = client.get("/assets/app.js")
            assert asset_res.status_code == 200
            assert "console.log('ok')" in asset_res.text

            traversal = client.get("/../secret.txt")
            assert traversal.status_code == 200
            assert "HEALTH KAVACH AI" in traversal.text
    finally:
        monkeypatch.delenv("FRONTEND_DIST_DIR", raising=False)
        get_settings.cache_clear()

"""Single-container startup entrypoint for HEALTH KAVACH AI (HF Spaces / Railway / Render)."""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import PROJECT_ROOT, get_settings  # noqa: E402
from app.core.logging import configure_logging  # noqa: E402
from app.services.ingestion.validator import validate_dataset_folder  # noqa: E402
from app.utils.paths import resolve_project_path  # noqa: E402
import run as pipeline_runner  # noqa: E402


def _bootstrap_pipeline_if_ready() -> None:
    """Populate DuckDB on first boot if a dataset folder and HMAC secret are mounted."""
    logger = logging.getLogger("cliniq.audit")
    settings = get_settings()

    duckdb_path = resolve_project_path(settings.duckdb_path, PROJECT_ROOT)
    reports_dir = resolve_project_path(settings.reports_dir, PROJECT_ROOT)
    raw_data_dir = resolve_project_path(settings.raw_data_dir, PROJECT_ROOT)

    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    run_on_boot = os.environ.get("CLINIQ_RUN_ON_BOOT", "").strip().lower() in {"1", "true", "yes"}
    if duckdb_path.exists() and duckdb_path.stat().st_size > 0 and not run_on_boot:
        logger.info("Using existing DuckDB storage at %s", duckdb_path.name)
        return

    validation = validate_dataset_folder(str(raw_data_dir))
    if not validation.is_valid:
        logger.info(
            "Dataset folder not mounted at %s; starting web server without pipeline ingestion.",
            raw_data_dir,
        )
        return

    if not settings.hmac_secret or settings.hmac_secret.startswith("CHANGE_ME"):
        logger.warning(
            "CLINIQ_HMAC_SECRET is missing or placeholder; skipping automatic Privacy Shield run."
        )
        return

    logger.info("Running initial Phases 1-4 pipeline bootstrap from mounted dataset folder...")
    exit_code = pipeline_runner.main(["--data", str(raw_data_dir)])
    if exit_code != 0:
        logger.error("Pipeline bootstrap returned non-zero exit code %s.", exit_code)


def main() -> None:
    configure_logging()
    _bootstrap_pipeline_if_ready()

    host = os.environ.get("BACKEND_HOST", "0.0.0.0")
    port = os.environ.get("PORT", "7860")

    os.execvp(
        sys.executable,
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            host,
            "--port",
            str(port),
        ],
    )


if __name__ == "__main__":
    main()

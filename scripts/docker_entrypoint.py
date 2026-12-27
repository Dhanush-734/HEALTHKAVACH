"""Single-container startup entrypoint for HEALTH KAVACH AI (Render / Railway / Docker)."""

from __future__ import annotations

import logging
import os
import posixpath
import shutil
import sys
import tarfile
import tempfile
import urllib.parse
import urllib.request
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


def extract_runtime_bundle_safely(
    archive_path: Path,
    duckdb_path: Path,
    reports_dir: Path,
) -> None:
    """Safely extract a pre-built privacy-shielded bundle into duckdb_path and reports_dir."""
    duckdb_target = duckdb_path.resolve()
    reports_root = reports_dir.resolve()
    duckdb_target.parent.mkdir(parents=True, exist_ok=True)
    reports_root.mkdir(parents=True, exist_ok=True)

    with tarfile.open(archive_path, mode="r:gz") as tf:
        for member in tf.getmembers():
            if member.isdir():
                continue
            if not member.isreg() or member.issym() or member.islnk():
                raise ValueError(f"Unsupported non-regular archive entry: {member.name}")

            raw_name = member.name.replace("\\", "/")
            if raw_name.startswith("/") or ".." in raw_name.split("/"):
                raise ValueError(f"Unsafe archive path traversal attempt: {member.name}")

            normalized = posixpath.normpath(raw_name).lstrip("./")
            if normalized.startswith("/") or ".." in Path(normalized).parts:
                raise ValueError(f"Unsafe archive path traversal attempt: {member.name}")

            target: Path | None = None
            if normalized in {"cliniq.duckdb", "data/processed/cliniq.duckdb"}:
                target = duckdb_target
            elif normalized.startswith("reports/") and Path(normalized).suffix in {".json", ".csv"}:
                rel = Path(normalized).relative_to("reports")
                candidate = (reports_root / rel).resolve()
                if not candidate.is_relative_to(reports_root):
                    raise ValueError(f"Unsafe report archive path: {member.name}")
                target = candidate

            if target is None:
                continue

            target.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(member)
            if src is None:
                continue
            with src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)


class _CrossHostSafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Strip Authorization header when following cross-origin CDN redirects."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        new_req = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new_req is None:
            return None
        orig_host = urllib.parse.urlparse(req.full_url).netloc
        new_host = urllib.parse.urlparse(new_req.full_url).netloc
        if orig_host != new_host:
            for hdr in list(new_req.headers):
                if hdr.lower() == "authorization":
                    new_req.remove_header(hdr)
            for hdr in list(new_req.unredirected_hdrs):
                if hdr.lower() == "authorization":
                    new_req.unredirected_hdrs.pop(hdr, None)
        return new_req


def _restore_runtime_bundle_if_configured(
    duckdb_path: Path,
    reports_dir: Path,
    logger: logging.Logger,
) -> bool:
    """Download an optional private runtime bundle (.tar.gz) when DB storage is absent."""
    bundle_url = os.environ.get("CLINIQ_RUNTIME_BUNDLE_URL", "").strip()
    if not bundle_url:
        return False
    if not bundle_url.startswith(("https://", "http://")):
        logger.warning("Ignoring invalid CLINIQ_RUNTIME_BUNDLE_URL scheme.")
        return False

    logger.info("Downloading configured runtime bundle for stateless container boot...")
    headers = {"User-Agent": "health-kavach-ai/1.0"}
    token = os.environ.get("CLINIQ_RUNTIME_BUNDLE_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        with tempfile.NamedTemporaryFile(suffix=".tar.gz", delete=False) as tmp_file:
            tmp_path = Path(tmp_file.name)
        opener = urllib.request.build_opener(_CrossHostSafeRedirectHandler())
        req = urllib.request.Request(bundle_url, headers=headers)
        with opener.open(req, timeout=180) as resp, open(tmp_path, "wb") as out:
            shutil.copyfileobj(resp, out)
        extract_runtime_bundle_safely(tmp_path, duckdb_path=duckdb_path, reports_dir=reports_dir)
        logger.info("Runtime bundle restored cleanly.")
        return duckdb_path.exists() and duckdb_path.stat().st_size > 0
    except Exception as exc:
        logger.warning("Runtime bundle restore failed: %s", exc)
        return False
    finally:
        if "tmp_path" in locals() and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def _bootstrap_pipeline_if_ready() -> None:
    """Populate DuckDB on first boot if a dataset folder or private runtime bundle is present."""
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

    if not run_on_boot and _restore_runtime_bundle_if_configured(duckdb_path, reports_dir, logger):
        return

    validation = validate_dataset_folder(str(raw_data_dir))
    if not validation.is_valid:
        logger.info(
            "Dataset folder not mounted at %s; starting web server in ready mode.",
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

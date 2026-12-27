"""Unit tests for container runtime bundle safety checks."""

import io
import urllib.request
from pathlib import Path
import tarfile
import pytest

from scripts.docker_entrypoint import (
    _CrossHostSafeRedirectHandler,
    extract_runtime_bundle_safely,
)


def test_extract_runtime_bundle_allows_valid_targets_only(tmp_path: Path) -> None:
    archive_path = tmp_path / "bundle.tar.gz"
    src_db = tmp_path / "src.duckdb"
    src_db.write_bytes(b"duckdb-placeholder")
    src_rep = tmp_path / "research_report.json"
    src_rep.write_text('{"status": "ok"}', encoding="utf-8")

    with tarfile.open(archive_path, "w:gz") as tf:
        tf.add(src_db, arcname="data/processed/cliniq.duckdb")
        tf.add(src_rep, arcname="reports/research_report.json")
        tf.add(src_rep, arcname="unexpected/ignored.txt")

    dest_db = tmp_path / "out" / "cliniq.duckdb"
    dest_reports = tmp_path / "out" / "reports"
    extract_runtime_bundle_safely(archive_path, duckdb_path=dest_db, reports_dir=dest_reports)

    assert dest_db.read_bytes() == b"duckdb-placeholder"
    assert (dest_reports / "research_report.json").exists()
    assert not (tmp_path / "out" / "unexpected").exists()


def test_extract_runtime_bundle_rejects_path_traversal(tmp_path: Path) -> None:
    archive_path = tmp_path / "evil.tar.gz"
    data = b"bad"

    with tarfile.open(archive_path, "w:gz") as tf:
        info = tarfile.TarInfo(name="reports/../../escape.txt")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))

    with pytest.raises(ValueError, match="Unsafe archive path traversal"):
        extract_runtime_bundle_safely(
            archive_path,
            duckdb_path=tmp_path / "out" / "cliniq.duckdb",
            reports_dir=tmp_path / "out" / "reports",
        )


def test_cross_host_redirect_strips_authorization_header() -> None:
    handler = _CrossHostSafeRedirectHandler()
    orig_req = urllib.request.Request(
        "https://huggingface.co/datasets/org/repo/resolve/main/bundle.tar.gz",
        headers={"Authorization": "Bearer secret-token", "User-Agent": "test"},
    )
    redirected = handler.redirect_request(
        orig_req,
        io.BytesIO(b""),
        302,
        "Found",
        {},
        "https://cdn-lfs.xethub.hf.co/signed-object",
    )
    assert redirected is not None
    assert "Authorization" not in redirected.headers
    assert "Authorization" not in redirected.unredirected_hdrs
    assert redirected.headers.get("User-agent") == "test"

    same_host = handler.redirect_request(
        orig_req,
        io.BytesIO(b""),
        302,
        "Found",
        {},
        "https://huggingface.co/other-path",
    )
    assert same_host is not None
    assert same_host.headers.get("Authorization") == "Bearer secret-token"

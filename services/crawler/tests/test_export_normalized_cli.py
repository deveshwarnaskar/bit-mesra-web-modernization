"""CLI tests for bit-crawler export-normalized subcommand (CRAWL-025)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

from bit_crawler.cli import main
from bit_crawler.db import connect_database, migrate
from bit_crawler.http.models import CaseInsensitiveMapping, FetchResult
from bit_crawler.snapshots.store import SnapshotStore

SAMPLE_MANIFEST_SHA = "6d685a1595ab4492d9312cde52db3f838156458a98df4671aba24312d33c2edc"
SAMPLE_RUN_ID = "gate3-2026-09-28"
SAMPLE_GEN_AT = "2026-09-28T18:00:00Z"


def _setup_test_env(tmp_path: Path) -> tuple[Path, Path, Path]:
    db_file = tmp_path / "crawler.db"
    migrate(db_file)

    storage_root = tmp_path / "snapshots"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    # Populate a sample generic page
    url = "https://bitmesra.ac.in/content/about"
    body = (
        b"<!DOCTYPE html><html><head><title>About</title></head>"
        b"<body><h1>About BIT</h1></body></html>"
    )
    sha = hashlib.sha256(body).hexdigest()
    fetch_res = FetchResult(
        requested_url=url,
        normalized_url=url,
        method="GET",
        status_code=200,
        response_url=url,
        headers=CaseInsensitiveMapping({"content-type": "text/html; charset=utf-8"}),
        body=body,
        attempt_count=1,
    )
    store.store(
        fetch_res,
        fetched_at=datetime(2026, 9, 28, 12, 0, 0, tzinfo=UTC),
        run_id=SAMPLE_RUN_ID,
    )

    conn = connect_database(db_file)
    conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, content_type, content_hash, "
        "first_seen_at, last_seen_at, fetched_at, fetch_count"
        ") VALUES (?, ?, 'https', 'bitmesra.ac.in', '/content/about', '', 'page', "
        "'fetched', 200, 'text/html; charset=utf-8', ?, "
        "'2026-09-28T00:00:00Z', '2026-09-28T00:00:00Z', '2026-09-28T12:00:00Z', 1)",
        (url, url, sha),
    )
    conn.close()

    output_dir = tmp_path / "export_out"
    return db_file, storage_root, output_dir


def test_cli_export_normalized_success(tmp_path: Path, capsys) -> None:
    db_file, storage_root, output_dir = _setup_test_env(tmp_path)

    argv = [
        "export-normalized",
        "--db",
        str(db_file),
        "--storage-root",
        str(storage_root),
        "--run-id",
        SAMPLE_RUN_ID,
        "--output-dir",
        str(output_dir),
        "--generated-at",
        SAMPLE_GEN_AT,
        "--evidence-manifest-sha256",
        SAMPLE_MANIFEST_SHA,
        "--snapshot-version",
        "2",
        "--evidence-label",
        "Gate 3 Baseline",
    ]

    ret = main(argv)
    assert ret == 0

    assert (output_dir / "normalized-snapshot-v2.json").is_file()
    assert (output_dir / "normalization-review.json").is_file()
    assert (output_dir / "normalization-summary.json").is_file()

    captured = capsys.readouterr()
    assert "exported successfully" in captured.out


def test_cli_export_normalized_missing_db(tmp_path: Path, capsys) -> None:
    storage_root = tmp_path / "snapshots"
    (storage_root / SAMPLE_RUN_ID).mkdir(parents=True)
    output_dir = tmp_path / "export_out"

    argv = [
        "export-normalized",
        "--db",
        str(tmp_path / "nonexistent.db"),
        "--storage-root",
        str(storage_root),
        "--run-id",
        SAMPLE_RUN_ID,
        "--output-dir",
        str(output_dir),
        "--generated-at",
        SAMPLE_GEN_AT,
        "--evidence-manifest-sha256",
        SAMPLE_MANIFEST_SHA,
    ]

    ret = main(argv)
    assert ret == 2
    captured = capsys.readouterr()
    assert "does not exist" in captured.err


def test_cli_export_normalized_invalid_generated_at(tmp_path: Path, capsys) -> None:
    db_file, storage_root, output_dir = _setup_test_env(tmp_path)

    argv = [
        "export-normalized",
        "--db",
        str(db_file),
        "--storage-root",
        str(storage_root),
        "--run-id",
        SAMPLE_RUN_ID,
        "--output-dir",
        str(output_dir),
        "--generated-at",
        "2026-09-28T18:00:00",  # naive, missing timezone
        "--evidence-manifest-sha256",
        SAMPLE_MANIFEST_SHA,
    ]

    ret = main(argv)
    assert ret == 2
    captured = capsys.readouterr()
    assert "Invalid --generated-at" in captured.err


def test_cli_export_normalized_invalid_manifest_sha(tmp_path: Path, capsys) -> None:
    db_file, storage_root, output_dir = _setup_test_env(tmp_path)

    argv = [
        "export-normalized",
        "--db",
        str(db_file),
        "--storage-root",
        str(storage_root),
        "--run-id",
        SAMPLE_RUN_ID,
        "--output-dir",
        str(output_dir),
        "--generated-at",
        SAMPLE_GEN_AT,
        "--evidence-manifest-sha256",
        "invalid-sha",
    ]

    ret = main(argv)
    assert ret == 2
    captured = capsys.readouterr()
    assert "must be exactly 64 hex" in captured.err


def test_cli_export_normalized_overwrite_behavior(tmp_path: Path, capsys) -> None:
    db_file, storage_root, output_dir = _setup_test_env(tmp_path)
    output_dir.mkdir(parents=True)
    (output_dir / "normalized-snapshot-v2.json").write_text("old", encoding="utf-8")

    argv_no_overwrite = [
        "export-normalized",
        "--db",
        str(db_file),
        "--storage-root",
        str(storage_root),
        "--run-id",
        SAMPLE_RUN_ID,
        "--output-dir",
        str(output_dir),
        "--generated-at",
        SAMPLE_GEN_AT,
        "--evidence-manifest-sha256",
        SAMPLE_MANIFEST_SHA,
    ]

    ret = main(argv_no_overwrite)
    assert ret == 2
    captured = capsys.readouterr()
    assert "already exist" in captured.err

    # With --overwrite
    argv_overwrite = argv_no_overwrite + ["--overwrite"]
    ret2 = main(argv_overwrite)
    assert ret2 == 0
    snap_content = (output_dir / "normalized-snapshot-v2.json").read_text(
        encoding="utf-8"
    )
    assert snap_content != "old"


def test_cli_export_normalized_rejects_live_flag(tmp_path: Path) -> None:
    db_file, storage_root, output_dir = _setup_test_env(tmp_path)

    argv = [
        "export-normalized",
        "--live",
        "--db",
        str(db_file),
        "--storage-root",
        str(storage_root),
        "--run-id",
        SAMPLE_RUN_ID,
        "--output-dir",
        str(output_dir),
        "--generated-at",
        SAMPLE_GEN_AT,
        "--evidence-manifest-sha256",
        SAMPLE_MANIFEST_SHA,
    ]

    import pytest

    with pytest.raises(SystemExit) as exc_info:
        main(argv)
    assert exc_info.value.code != 0

"""Tests for offline Gate 3 status and readiness inspection (CRAWL-017B).

Strictly read-only, deterministic, offline inspection tests.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from bit_crawler.cli import build_parser, main
from bit_crawler.db.connection import connect_database
from bit_crawler.db.migrations import migrate
from bit_crawler.discovery.status import (
    GATE3_REPORT_FILES,
    STATUS_PROVENANCE_REVIEW_REQUIRED,
    STATUS_RESUME_REQUIRED,
    format_gate3_status,
    get_gate3_status,
)
from bit_crawler.registry.enums import (
    CrawlState,
    DiscoverySourceType,
    UrlClassification,
)
from bit_crawler.registry.repository import RegistryRepository


def _populate_clean_gate3_db(db_path: Path) -> None:
    """Create a migrated database with 1 fetched URL having provenance."""
    migrate(db_path)
    conn = connect_database(db_path)
    repo = RegistryRepository(conn)
    now = datetime.now(UTC)
    record = repo.register_url(
        raw_url="https://bitmesra.ac.in/",
        normalized_url="https://bitmesra.ac.in/",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.FETCHED,
        seen_at=now,
    )
    repo.record_discovery(
        url_id=record.id,
        source_type=DiscoverySourceType.HOMEPAGE_MANUAL_SEED,
        discovered_raw_url="https://bitmesra.ac.in/",
        discovered_at=now,
    )
    conn.close()


def _create_complete_reports_dir(reports_dir: Path) -> Path:
    """Create all 13 required Gate 3 report files in reports_dir."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    for name in GATE3_REPORT_FILES:
        (reports_dir / name).write_text(f"dummy content for {name}\n", encoding="utf-8")
    return reports_dir


# 1. parser exposes status subcommand with --db and optional --reports-dir
def test_parser_exposes_status_subcommand():
    parser = build_parser()
    args = parser.parse_args(["status", "--db", "test.db"])
    assert args.subcommand == "status"
    assert args.db == Path("test.db")
    assert args.reports_dir is None

    args_with_reports = parser.parse_args(
        ["status", "--db", "test.db", "--reports-dir", "/tmp/reports"]
    )
    assert args_with_reports.subcommand == "status"
    assert args_with_reports.db == Path("test.db")
    assert args_with_reports.reports_dir == Path("/tmp/reports")


# 2. nonexistent DB does not get created and returns CLI error (exit code 2)
def test_nonexistent_db_fails_and_is_not_created(tmp_path: Path, capsys):
    db_path = tmp_path / "does_not_exist.db"
    assert not db_path.exists()

    code = main(["status", "--db", str(db_path)])
    assert code == 2
    assert not db_path.exists()
    captured = capsys.readouterr()
    assert "Error: --db path does not exist" in captured.err


def test_directory_as_db_path_fails(tmp_path: Path, capsys):
    dir_path = tmp_path / "somedir.db"
    dir_path.mkdir()

    code = main(["status", "--db", str(dir_path)])
    assert code == 2
    captured = capsys.readouterr()
    assert "Error: --db path is not a file" in captured.err


def test_nonexistent_reports_dir_fails_with_code_2(tmp_path: Path, capsys):
    db_path = tmp_path / "test.db"
    _populate_clean_gate3_db(db_path)
    bad_reports = tmp_path / "missing_reports_dir"

    code = main(["status", "--db", str(db_path), "--reports-dir", str(bad_reports)])
    assert code == 2
    captured = capsys.readouterr()
    assert "Error: --reports-dir does not exist or is not a directory" in captured.err


# 3. status is read-only: database bytes/mtime or row contents remain unchanged
def test_status_is_strictly_read_only(tmp_path: Path):
    db_path = tmp_path / "readonly_test.db"
    _populate_clean_gate3_db(db_path)

    initial_bytes = db_path.read_bytes()
    initial_mtime = db_path.stat().st_mtime_ns

    code = main(["status", "--db", str(db_path)])
    assert code == 0

    assert db_path.read_bytes() == initial_bytes
    assert db_path.stat().st_mtime_ns == initial_mtime

    conn = sqlite3.connect(f"file:{db_path.resolve().as_posix()}?mode=ro", uri=True)
    count = conn.execute("SELECT COUNT(*) FROM urls").fetchone()[0]
    conn.close()
    assert count == 1


# 4. remaining_work formula is exact: pending + queued + fetching + failed_retryable
def test_remaining_work_formula_exact(tmp_path: Path):
    db_path = tmp_path / "formula.db"
    migrate(db_path)
    conn = connect_database(db_path)
    repo = RegistryRepository(conn)
    now = datetime.now(UTC)

    # Insert one of each crawl state
    states = [
        (CrawlState.PENDING, "pending"),
        (CrawlState.QUEUED, "queued"),
        (CrawlState.FETCHING, "fetching"),
        (CrawlState.FAILED_RETRYABLE, "failed_retryable"),
        (CrawlState.FETCHED, "fetched"),
        (CrawlState.FAILED_TERMINAL, "failed_terminal"),
        (CrawlState.REVIEW_REQUIRED, "review_required"),
        (CrawlState.EXCLUDED, "excluded"),
    ]
    for state, name in states:
        rec = repo.register_url(
            raw_url=f"https://bitmesra.ac.in/{name}",
            normalized_url=f"https://bitmesra.ac.in/{name}",
            classification=UrlClassification.PAGE,
            crawl_state=state,
            seen_at=now,
        )
        repo.record_discovery(
            url_id=rec.id,
            source_type=DiscoverySourceType.HOMEPAGE_MANUAL_SEED,
            discovered_raw_url=f"https://bitmesra.ac.in/{name}",
            discovered_at=now,
        )
    conn.close()

    result = get_gate3_status(db_path)
    assert result.total_registered_urls == 8
    assert result.pending == 1
    assert result.queued == 1
    assert result.fetching == 1
    assert result.failed_retryable == 1
    assert result.fetched == 1
    assert result.failed_terminal == 1
    assert result.review_required == 1
    assert result.excluded == 1
    # remaining_work = pending + queued + fetching + failed_retryable = 4
    assert result.remaining_work == 4
    assert result.queue_exhausted is False
    assert result.status == STATUS_RESUME_REQUIRED


# 5. queue exhausted -> READY_FOR_GATE3_REVIEW when provenance is complete
# and reports not requested; output says reports not checked
def test_ready_for_gate3_review_without_reports(tmp_path: Path, capsys):
    db_path = tmp_path / "ready_no_reports.db"
    _populate_clean_gate3_db(db_path)

    code = main(["status", "--db", str(db_path)])
    assert code == 0

    captured = capsys.readouterr()
    assert "status: READY_FOR_GATE3_REVIEW" in captured.out
    assert "reports checked: no" in captured.out
    assert "reports not checked" in captured.out
    assert (
        "perform human evidence review; do not automatically start Gate 4."
        in captured.out
    )


# 6. pending/queued/fetching/failed_retryable each independently force RESUME_REQUIRED
@pytest.mark.parametrize(
    "crawl_state",
    [
        CrawlState.PENDING,
        CrawlState.QUEUED,
        CrawlState.FETCHING,
        CrawlState.FAILED_RETRYABLE,
    ],
)
def test_active_states_independently_force_resume_required(
    tmp_path: Path,
    crawl_state: CrawlState,
):
    db_path = tmp_path / f"state_{crawl_state.value}.db"
    migrate(db_path)
    conn = connect_database(db_path)
    repo = RegistryRepository(conn)
    now = datetime.now(UTC)
    rec = repo.register_url(
        raw_url="https://bitmesra.ac.in/item",
        normalized_url="https://bitmesra.ac.in/item",
        classification=UrlClassification.PAGE,
        crawl_state=crawl_state,
        seen_at=now,
    )
    repo.record_discovery(
        url_id=rec.id,
        source_type=DiscoverySourceType.HOMEPAGE_MANUAL_SEED,
        discovered_raw_url="https://bitmesra.ac.in/item",
        discovered_at=now,
    )
    conn.close()

    result = get_gate3_status(db_path)
    assert result.remaining_work == 1
    assert result.queue_exhausted is False
    assert result.status == STATUS_RESUME_REQUIRED

    code = main(["status", "--db", str(db_path)])
    assert code == 3


# 7. provenance missing forces PROVENANCE_REVIEW_REQUIRED after queue exhaustion
def test_provenance_missing_forces_provenance_review_required(tmp_path: Path, capsys):
    db_path = tmp_path / "orphan.db"
    migrate(db_path)
    conn = connect_database(db_path)
    repo = RegistryRepository(conn)
    now = datetime.now(UTC)
    # Register URL with no discovery record
    repo.register_url(
        raw_url="https://bitmesra.ac.in/orphan",
        normalized_url="https://bitmesra.ac.in/orphan",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.FETCHED,
        seen_at=now,
    )
    conn.close()

    result = get_gate3_status(db_path)
    assert result.queue_exhausted is True
    assert result.provenance_missing_count == 1
    assert result.status == STATUS_PROVENANCE_REVIEW_REQUIRED

    code = main(["status", "--db", str(db_path)])
    assert code == 3
    captured = capsys.readouterr()
    assert "status: PROVENANCE_REVIEW_REQUIRED" in captured.out
    assert "investigate provenance before freeze" in captured.out


# 8. complete report directory yields report_set_complete
def test_complete_reports_directory_yields_ready_for_gate3_review(
    tmp_path: Path, capsys
):
    db_path = tmp_path / "complete_reports.db"
    _populate_clean_gate3_db(db_path)
    reports_dir = _create_complete_reports_dir(tmp_path / "reports")

    code = main(["status", "--db", str(db_path), "--reports-dir", str(reports_dir)])
    assert code == 0

    captured = capsys.readouterr()
    assert "status: READY_FOR_GATE3_REVIEW" in captured.out
    assert "reports checked: yes" in captured.out
    assert "report files present: 13/13" in captured.out
    assert "missing reports: none" in captured.out
    assert (
        "perform human evidence review; do not automatically start Gate 4."
        in captured.out
    )


# 9. missing reports produce deterministic alphabetical missing-file list
# and REPORTS_REQUIRED
def test_missing_reports_produce_alphabetical_list_and_reports_required(
    tmp_path: Path, capsys
):
    db_path = tmp_path / "missing_reports.db"
    _populate_clean_gate3_db(db_path)
    reports_dir = _create_complete_reports_dir(tmp_path / "reports")

    # Delete 2 files
    (reports_dir / "documents.csv").unlink()
    (reports_dir / "assets.csv").unlink()

    code = main(["status", "--db", str(db_path), "--reports-dir", str(reports_dir)])
    assert code == 3

    captured = capsys.readouterr()
    assert "status: REPORTS_REQUIRED" in captured.out
    assert "reports checked: yes" in captured.out
    assert "report files present: 11/13" in captured.out
    # Alphabetical order: assets.csv before documents.csv
    assert "missing reports: assets.csv, documents.csv" in captured.out
    assert (
        "generate/verify final reports through normal CRAWL-017 completion path."
        in captured.out
    )


# 10. true protected/document/asset/external/template-junk counts are reported correctly
def test_classification_counts_reported_correctly(tmp_path: Path):
    db_path = tmp_path / "counts.db"
    migrate(db_path)
    conn = connect_database(db_path)
    repo = RegistryRepository(conn)
    now = datetime.now(UTC)

    items = [
        ("https://bitmesra.ac.in/doc1.pdf", UrlClassification.DOCUMENT),
        ("https://bitmesra.ac.in/asset1.png", UrlClassification.ASSET),
        ("https://bitmesra.ac.in/asset2.css", UrlClassification.ASSET),
        (
            "https://external.example.com/ref",
            UrlClassification.EXTERNAL_REFERENCE,
        ),
        (
            "https://service.example.com/api",
            UrlClassification.EXTERNAL_SERVICE,
        ),
        (
            "https://erp.bitmesra.ac.in/login",
            UrlClassification.PROTECTED_SERVICE,
        ),
        (
            "https://bitmesra.ac.in/junk?tab=1",
            UrlClassification.LEGACY_TEMPLATE_JUNK_CANDIDATE,
        ),
    ]
    for url, cls in items:
        rec = repo.register_url(
            raw_url=url,
            normalized_url=url,
            classification=cls,
            crawl_state=CrawlState.EXCLUDED,
            seen_at=now,
        )
        repo.record_discovery(
            url_id=rec.id,
            source_type=DiscoverySourceType.HOMEPAGE_MANUAL_SEED,
            discovered_raw_url=url,
            discovered_at=now,
        )
    conn.close()

    result = get_gate3_status(db_path)
    assert result.document_count == 1
    assert result.asset_count == 2
    assert result.external_count == 2  # 1 external_ref + 1 external_service
    assert result.protected_count == 1
    assert result.template_junk_count == 1
    assert result.excluded == 7
    assert result.queue_exhausted is True


# 11. missing required tables fail without migration
def test_missing_required_tables_fail_without_migration(tmp_path: Path, capsys):
    db_path = tmp_path / "empty.db"
    # Create empty database with no tables
    conn = sqlite3.connect(str(db_path))
    conn.execute("CREATE TABLE other_table (id INT)")
    conn.close()

    code = main(["status", "--db", str(db_path)])
    assert code == 1
    captured = capsys.readouterr()
    assert (
        "Required tables ('urls', 'discoveries') not found in database" in captured.err
    )

    # Verify tables still missing (no migrations were run)
    conn = sqlite3.connect(str(db_path))
    tables = [
        r[0]
        for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    ]
    conn.close()
    assert "urls" not in tables
    assert "discoveries" not in tables


# 12. simulated sqlite busy/OperationalError path maps to DB_BUSY without mutation
def test_simulated_sqlite_busy_maps_to_db_busy(tmp_path: Path, capsys):
    db_path = tmp_path / "busy.db"
    _populate_clean_gate3_db(db_path)
    initial_bytes = db_path.read_bytes()

    def mock_connect(*args, **kwargs):
        raise sqlite3.OperationalError("database is locked")

    with patch("sqlite3.connect", side_effect=mock_connect):
        code = main(["status", "--db", str(db_path)])
        assert code == 4

    captured = capsys.readouterr()
    assert "status: DB_BUSY" in captured.out
    assert "database is busy; retry status later" in captured.out
    assert "retry status later" in captured.out
    assert db_path.read_bytes() == initial_bytes


# 13. output order is deterministic
def test_output_order_is_deterministic(tmp_path: Path):
    db_path = tmp_path / "order.db"
    _populate_clean_gate3_db(db_path)

    result = get_gate3_status(db_path)
    output = format_gate3_status(result)

    lines = [line for line in output.splitlines() if line]
    expected_order = [
        "============================================================",
        "BIT MESRA CRAWLER \u2014 GATE 3 STATUS",
        "============================================================",
        f"database: {db_path}",
        "read mode: read-only",
        "status: READY_FOR_GATE3_REVIEW",
        "total registered URLs: 1",
        "remaining work: 0",
        "fetched: 1",
        "pending: 0",
        "queued: 0",
        "fetching: 0",
        "failed_retryable: 0",
        "failed_terminal: 0",
        "review_required: 0",
        "excluded: 0",
        "document count: 0",
        "asset count: 0",
        "external count: 0",
        "protected count: 0",
        "template junk candidates: 0",
        "provenance missing count: 0",
        "queue exhausted: yes",
        "reports checked: no",
        "report files present: N/A (reports not checked)",
        "missing reports: none (reports not checked)",
        "============================================================",
        "Notice: DB-level readiness only; reports were not checked.",
        "Next action:",
        (
            "- for READY_FOR_GATE3_REVIEW: perform human evidence review; "
            "do not automatically start Gate 4."
        ),
    ]
    assert lines == expected_order

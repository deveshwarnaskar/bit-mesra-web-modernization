"""Tests for offline Gate 3 evidence consistency validator (CRAWL-017C).

Strictly read-only, deterministic offline consistency validation tests.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from bit_crawler.cli import build_parser, main
from bit_crawler.db.connection import connect_database
from bit_crawler.db.migrations import migrate
from bit_crawler.discovery.validation import (
    FAIL_ANOMALY_INVENTORY_INCOMPLETE,
    FAIL_INTERNAL_CLASSIFICATION_MISSING,
    FAIL_OUT_OF_SCOPE_CONTENT_FETCHED,
    FAIL_PROTECTED_CONTENT_FETCHED,
    FAIL_PROVENANCE_INCOMPLETE,
    FAIL_QUEUE_NOT_EXHAUSTED,
    FAIL_REPORT_DB_MISMATCH,
    FAIL_REPORT_SCHEMA_INVALID,
    FAIL_REPORT_SET_INCOMPLETE,
    FAIL_ROUTE_FAMILY_INVENTORY_INVALID,
    RESULT_PASS,
    validate_gate3_evidence,
)
from bit_crawler.registry.enums import (
    CrawlState,
    DiscoverySourceType,
    UrlClassification,
)
from bit_crawler.registry.repository import RegistryRepository
from bit_crawler.reports.generator import DiscoveryReportGenerator


def _create_consistent_gate3_package(
    db_path: Path,
    reports_dir: Path,
    *,
    with_review_required: bool = False,
) -> None:
    """Create a fully consistent Gate 3 SQLite database and report directory."""
    migrate(db_path)
    conn = connect_database(db_path)
    repo = RegistryRepository(conn)
    now = datetime.now(UTC)

    # 1. Internal fetched page
    p1 = repo.register_url(
        raw_url="https://bitmesra.ac.in/",
        normalized_url="https://bitmesra.ac.in/",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.FETCHED,
        seen_at=now,
    )
    repo.record_discovery(
        url_id=p1.id,
        source_type=DiscoverySourceType.HOMEPAGE_MANUAL_SEED,
        discovered_raw_url="https://bitmesra.ac.in/",
        discovered_at=now,
    )

    # 2. Internal document (excluded, fetch_count 0)
    d1 = repo.register_url(
        raw_url="https://bitmesra.ac.in/notice.pdf",
        normalized_url="https://bitmesra.ac.in/notice.pdf",
        classification=UrlClassification.DOCUMENT,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )
    repo.record_discovery(
        url_id=d1.id,
        source_type=DiscoverySourceType.CRAWLER_INTERNAL_LINK,
        discovered_raw_url="https://bitmesra.ac.in/notice.pdf",
        discovered_at=now,
    )

    # 3. Internal asset (excluded, fetch_count 0)
    a1 = repo.register_url(
        raw_url="https://bitmesra.ac.in/logo.png",
        normalized_url="https://bitmesra.ac.in/logo.png",
        classification=UrlClassification.ASSET,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )
    repo.record_discovery(
        url_id=a1.id,
        source_type=DiscoverySourceType.CRAWLER_INTERNAL_LINK,
        discovered_raw_url="https://bitmesra.ac.in/logo.png",
        discovered_at=now,
    )

    # 4. Protected service (excluded, fetch_count 0)
    prot = repo.register_url(
        raw_url="https://bitmesra.ac.in/erp/",
        normalized_url="https://bitmesra.ac.in/erp/",
        classification=UrlClassification.PROTECTED_SERVICE,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )
    repo.record_discovery(
        url_id=prot.id,
        source_type=DiscoverySourceType.CRAWLER_INTERNAL_LINK,
        discovered_raw_url="https://bitmesra.ac.in/erp/",
        discovered_at=now,
    )

    # 5. External reference (excluded, fetch_count 0)
    ext = repo.register_url(
        raw_url="https://example.org/ref",
        normalized_url="https://example.org/ref",
        classification=UrlClassification.EXTERNAL_REFERENCE,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )
    repo.record_discovery(
        url_id=ext.id,
        source_type=DiscoverySourceType.CRAWLER_INTERNAL_LINK,
        discovered_raw_url="https://example.org/ref",
        discovered_at=now,
    )

    # 6. Failed terminal URL (fetch_count 1, error recorded)
    fail_u = repo.register_url(
        raw_url="https://bitmesra.ac.in/broken",
        normalized_url="https://bitmesra.ac.in/broken",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.FAILED_TERMINAL,
        seen_at=now,
    )
    repo.record_discovery(
        url_id=fail_u.id,
        source_type=DiscoverySourceType.CRAWLER_INTERNAL_LINK,
        discovered_raw_url="https://bitmesra.ac.in/broken",
        discovered_at=now,
    )
    conn.execute(
        "UPDATE urls SET http_status = 404, error_code = 'HTTP_404', "
        "fetch_count = 1 WHERE id = ?",
        (fail_u.id,),
    )
    conn.commit()

    if with_review_required:
        rev_u = repo.register_url(
            raw_url="https://bitmesra.ac.in/needs-review",
            normalized_url="https://bitmesra.ac.in/needs-review",
            classification=UrlClassification.PAGE,
            crawl_state=CrawlState.REVIEW_REQUIRED,
            seen_at=now,
        )
        repo.record_discovery(
            url_id=rev_u.id,
            source_type=DiscoverySourceType.CRAWLER_INTERNAL_LINK,
            discovered_raw_url="https://bitmesra.ac.in/needs-review",
            discovered_at=now,
        )
        conn.commit()

    generator = DiscoveryReportGenerator(conn, include_gate3=True)
    bundle = generator.generate_reports()
    bundle.write_to(reports_dir)
    conn.close()


# 1. CLI parser exposes validate-gate3 with required --db and --reports-dir
def test_parser_exposes_validate_gate3_subcommand():
    parser = build_parser()
    args = parser.parse_args(
        ["validate-gate3", "--db", "test.db", "--reports-dir", "/tmp/reports"]
    )
    assert args.subcommand == "validate-gate3"
    assert args.db == Path("test.db")
    assert args.reports_dir == Path("/tmp/reports")

    with pytest.raises(SystemExit):
        parser.parse_args(["validate-gate3", "--db", "test.db"])

    with pytest.raises(SystemExit):
        parser.parse_args(["validate-gate3", "--reports-dir", "/tmp/reports"])


# 2. nonexistent DB and invalid reports path return 2 and create nothing
def test_nonexistent_db_and_invalid_reports_path_return_2(tmp_path: Path, capsys):
    bad_db = tmp_path / "nonexistent.db"
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()

    code = main(
        ["validate-gate3", "--db", str(bad_db), "--reports-dir", str(reports_dir)]
    )
    assert code == 2
    assert not bad_db.exists()
    captured = capsys.readouterr()
    assert "Error: --db path does not exist" in captured.err

    # DB exists but reports_dir does not exist
    good_db = tmp_path / "exists.db"
    good_db.touch()
    bad_reports = tmp_path / "no_reports"

    code2 = main(
        ["validate-gate3", "--db", str(good_db), "--reports-dir", str(bad_reports)]
    )
    assert code2 == 2
    assert not bad_reports.exists()
    captured2 = capsys.readouterr()
    assert "Error: --reports-dir does not exist" in captured2.err


# 3. validation is read-only: DB rows/file mtime and report file bytes remain unchanged
def test_validation_is_strictly_read_only(tmp_path: Path):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    # Capture initial DB state
    db_mtime_before = db_path.stat().st_mtime_ns
    conn = sqlite3.connect(db_path)
    count_before = conn.execute("SELECT COUNT(*) FROM urls").fetchone()[0]
    conn.close()

    # Capture report bytes before
    reports_before = {
        f.name: f.read_bytes() for f in reports_dir.iterdir() if f.is_file()
    }

    result = validate_gate3_evidence(db_path, reports_dir)
    assert result.result == RESULT_PASS

    # Verify DB state unchanged
    db_mtime_after = db_path.stat().st_mtime_ns
    assert db_mtime_after == db_mtime_before
    conn = sqlite3.connect(db_path)
    count_after = conn.execute("SELECT COUNT(*) FROM urls").fetchone()[0]
    conn.close()
    assert count_after == count_before

    # Verify report files bytes unchanged
    reports_after = {
        f.name: f.read_bytes() for f in reports_dir.iterdir() if f.is_file()
    }
    assert reports_after == reports_before


# 4. a synthetic fully consistent exhausted DB+report package returns PASS/0
def test_synthetic_fully_consistent_exhausted_returns_pass_and_0(
    tmp_path: Path, capsys
):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 0

    captured = capsys.readouterr()
    assert "result: PASS" in captured.out
    assert "checks passed: 9/9" in captured.out
    assert "checks failed: 0" in captured.out
    assert "failure codes: none" in captured.out
    assert "Mechanical Gate-3 evidence checks passed." in captured.out
    assert "Gate 3 closed" not in captured.out


# 5. any pending/queued/fetching/failed_retryable state yields QUEUE_NOT_EXHAUSTED/3
@pytest.mark.parametrize(
    "bad_state",
    [
        CrawlState.PENDING,
        CrawlState.QUEUED,
        CrawlState.FETCHING,
        CrawlState.FAILED_RETRYABLE,
    ],
)
def test_unexhausted_queue_states_yield_queue_not_exhausted(
    tmp_path: Path, bad_state: CrawlState, capsys
):
    db_path = tmp_path / f"test_{bad_state.value}.db"
    reports_dir = tmp_path / f"reports_{bad_state.value}"
    _create_consistent_gate3_package(db_path, reports_dir)

    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE urls SET crawl_state = ? "
        "WHERE normalized_url = 'https://bitmesra.ac.in/'",
        (bad_state.value,),
    )
    conn.commit()
    conn.close()

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 3

    captured = capsys.readouterr()
    assert "result: FAIL" in captured.out
    assert FAIL_QUEUE_NOT_EXHAUSTED in captured.out


# 6. missing provenance yields PROVENANCE_INCOMPLETE/3
def test_missing_provenance_yields_fail_and_3(tmp_path: Path, capsys):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    conn = sqlite3.connect(db_path)
    conn.execute("DELETE FROM discoveries WHERE url_id = 1")
    conn.commit()
    conn.close()

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 3

    captured = capsys.readouterr()
    assert "result: FAIL" in captured.out
    assert FAIL_PROVENANCE_INCOMPLETE in captured.out


# 7. an internal unknown classification yields INTERNAL_CLASSIFICATION_MISSING/3
def test_internal_unknown_classification_yields_fail_and_3(tmp_path: Path, capsys):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE urls SET classification = 'unknown' "
        "WHERE normalized_url = 'https://bitmesra.ac.in/'"
    )
    conn.commit()
    conn.close()

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 3

    captured = capsys.readouterr()
    assert "result: FAIL" in captured.out
    assert FAIL_INTERNAL_CLASSIFICATION_MISSING in captured.out


# 8. each missing required report produces REPORT_SET_INCOMPLETE
def test_missing_required_report_produces_report_set_incomplete(tmp_path: Path, capsys):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    # Remove one required report file
    (reports_dir / "assets.csv").unlink()

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 3

    captured = capsys.readouterr()
    assert "result: FAIL" in captured.out
    assert FAIL_REPORT_SET_INCOMPLETE in captured.out


# 9. summary DB-count mismatch produces REPORT_DB_MISMATCH
def test_summary_db_count_mismatch_produces_report_db_mismatch(tmp_path: Path, capsys):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    summary_path = reports_dir / "summary.json"
    summary_data = json.loads(summary_path.read_text(encoding="utf-8"))
    summary_data["total_urls"] = 9999
    summary_path.write_text(json.dumps(summary_data, indent=2), encoding="utf-8")

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 3

    captured = capsys.readouterr()
    assert "result: FAIL" in captured.out
    assert FAIL_REPORT_DB_MISMATCH in captured.out


# 10. documents/assets/protected/template/unfetched/provenance CSV count mismatch
@pytest.mark.parametrize(
    "csv_name",
    [
        "documents.csv",
        "assets.csv",
        "protected_services.csv",
        "template_junk_candidates.csv",
        "unfetched_candidates.csv",
        "provenance_completeness.csv",
    ],
)
def test_csv_row_count_mismatch_detected(tmp_path: Path, csv_name: str, capsys):
    db_path = tmp_path / f"test_{csv_name}.db"
    reports_dir = tmp_path / f"reports_{csv_name}"
    _create_consistent_gate3_package(db_path, reports_dir)

    target_csv = reports_dir / csv_name
    target_csv.write_text(
        target_csv.read_text(encoding="utf-8") + "999,extra,extra,extra\n",
        encoding="utf-8",
    )

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 3

    captured = capsys.readouterr()
    assert "result: FAIL" in captured.out
    assert FAIL_REPORT_DB_MISMATCH in captured.out


# 11. malformed required CSV header yields REPORT_SCHEMA_INVALID
def test_malformed_csv_header_yields_report_schema_invalid(tmp_path: Path, capsys):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    doc_csv = reports_dir / "documents.csv"
    lines = doc_csv.read_text(encoding="utf-8").splitlines(keepends=True)
    lines[0] = "bad,header,columns\n"
    doc_csv.write_text("".join(lines), encoding="utf-8")

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 3

    captured = capsys.readouterr()
    assert "result: FAIL" in captured.out
    assert FAIL_REPORT_SCHEMA_INVALID in captured.out


# 12. invalid route_families.csv yields ROUTE_FAMILY_INVENTORY_INVALID
def test_invalid_route_families_csv_yields_route_family_inventory_invalid(
    tmp_path: Path, capsys
):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    rf_csv = reports_dir / "route_families.csv"
    rf_csv.write_text(
        "route_family,known_route_family,count\nhome,True,-5\n",
        encoding="utf-8",
    )

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 3

    captured = capsys.readouterr()
    assert "result: FAIL" in captured.out
    assert FAIL_ROUTE_FAMILY_INVENTORY_INVALID in captured.out


# 13. missing failure/review URL IDs yields ANOMALY_INVENTORY_INCOMPLETE
def test_missing_failure_review_url_ids_yields_anomaly_inventory_incomplete(
    tmp_path: Path, capsys
):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    fail_csv = reports_dir / "failures.csv"
    header = fail_csv.read_text(encoding="utf-8").splitlines()[0] + "\n"
    fail_csv.write_text(header, encoding="utf-8")

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 3

    captured = capsys.readouterr()
    assert "result: FAIL" in captured.out
    assert FAIL_ANOMALY_INVENTORY_INCOMPLETE in captured.out


# 14. protected_service with fetch_count > 0 yields PROTECTED_CONTENT_FETCHED
def test_protected_service_fetched_yields_protected_content_fetched(
    tmp_path: Path, capsys
):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE urls SET fetch_count = 1, crawl_state = 'fetched' "
        "WHERE classification = 'protected_service'"
    )
    conn.commit()
    conn.close()

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 3

    captured = capsys.readouterr()
    assert "result: FAIL" in captured.out
    assert FAIL_PROTECTED_CONTENT_FETCHED in captured.out


# 15. non-bitmesra host with fetch_count > 0 yields OUT_OF_SCOPE_CONTENT_FETCHED
def test_non_bitmesra_host_fetched_yields_out_of_scope_content_fetched(
    tmp_path: Path, capsys
):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE urls SET fetch_count = 1 WHERE host = 'example.org'")
    conn.commit()
    conn.close()

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 3

    captured = capsys.readouterr()
    assert "result: FAIL" in captured.out
    assert FAIL_OUT_OF_SCOPE_CONTENT_FETCHED in captured.out


# 16. review_required > 0 can still PASS when explicitly represented
def test_review_required_gt_zero_can_still_pass_when_explicitly_represented(
    tmp_path: Path, capsys
):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir, with_review_required=True)

    conn = sqlite3.connect(db_path)
    rev_cnt = conn.execute(
        "SELECT COUNT(*) FROM urls WHERE crawl_state = 'review_required'"
    ).fetchone()[0]
    conn.close()
    assert rev_cnt > 0

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 0

    captured = capsys.readouterr()
    assert "result: PASS" in captured.out
    assert "checks passed: 9/9" in captured.out
    assert "checks failed: 0" in captured.out
    assert "failure codes: none" in captured.out


# 17. multiple failures are collected and printed in deterministic order
def test_multiple_failures_collected_and_printed_in_deterministic_order(
    tmp_path: Path, capsys
):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE urls SET crawl_state = 'pending' "
        "WHERE normalized_url = 'https://bitmesra.ac.in/'"
    )
    conn.execute(
        "UPDATE urls SET fetch_count = 2 WHERE classification = 'protected_service'"
    )
    conn.commit()
    conn.close()

    (reports_dir / "documents.csv").unlink()

    code = main(
        ["validate-gate3", "--db", str(db_path), "--reports-dir", str(reports_dir)]
    )
    assert code == 3

    captured = capsys.readouterr()
    assert "result: FAIL" in captured.out
    assert FAIL_QUEUE_NOT_EXHAUSTED in captured.out
    assert FAIL_REPORT_SET_INCOMPLETE in captured.out
    assert FAIL_PROTECTED_CONTENT_FETCHED in captured.out

    out = captured.out
    pos_queue = out.find(FAIL_QUEUE_NOT_EXHAUSTED)
    pos_reports = out.find(FAIL_REPORT_SET_INCOMPLETE)
    pos_prot = out.find(FAIL_PROTECTED_CONTENT_FETCHED)
    assert pos_queue < pos_reports < pos_prot


# 18. DB_BUSY maps to exit 4 without mutation
def test_db_busy_maps_to_exit_4_without_mutation(tmp_path: Path, capsys):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    with patch(
        "sqlite3.connect",
        side_effect=sqlite3.OperationalError("database is locked"),
    ):
        code = main(
            [
                "validate-gate3",
                "--db",
                str(db_path),
                "--reports-dir",
                str(reports_dir),
            ]
        )
        assert code == 4

    captured = capsys.readouterr()
    assert "result: DB_BUSY" in captured.out
    assert "checks passed: 0/9" in captured.out
    assert "checks failed: 0" in captured.out


# 19. existing status command behavior remains unchanged
def test_existing_status_command_behavior_remains_unchanged(tmp_path: Path, capsys):
    db_path = tmp_path / "test.db"
    reports_dir = tmp_path / "reports"
    _create_consistent_gate3_package(db_path, reports_dir)

    code = main(["status", "--db", str(db_path)])
    assert code == 0
    captured = capsys.readouterr()
    assert "BIT MESRA CRAWLER — GATE 3 STATUS" in captured.out
    assert "status: READY_FOR_GATE3_REVIEW" in captured.out

    code2 = main(["status", "--db", str(db_path), "--reports-dir", str(reports_dir)])
    assert code2 == 0
    captured2 = capsys.readouterr()
    assert "BIT MESRA CRAWLER — GATE 3 STATUS" in captured2.out
    assert "status: READY_FOR_GATE3_REVIEW" in captured2.out
    assert "report files present: 13/13" in captured2.out

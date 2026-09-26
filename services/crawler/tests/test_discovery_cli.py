"""Comprehensive unit and integration tests for discovery CLI (CRAWL-017).

All tests execute strictly offline using httpx.MockTransport with ZERO live
networking.
"""

from __future__ import annotations

import csv
import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from bit_crawler.cli import build_parser, main
from bit_crawler.db.connection import connect_database
from bit_crawler.db.migrations import migrate
from bit_crawler.discovery.models import (
    DiscoveryConfig,
    validate_discovery_run_id,
)
from bit_crawler.discovery.orchestrator import DiscoveryOrchestrator
from bit_crawler.discovery.reconciliation import reconcile_url_classifications
from bit_crawler.http.fetcher import SafeFetcher
from bit_crawler.http.models import FetchConfig
from bit_crawler.recon.models import ReconImportIssue
from bit_crawler.registry.enums import (
    CrawlState,
    DiscoverySourceType,
    UrlClassification,
)
from bit_crawler.registry.repository import RegistryRepository
from bit_crawler.reports.generator import DiscoveryReportGenerator

# Constant sample evidence files
SAMPLE_SITEMAP = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    "  <url><loc>https://bitmesra.ac.in/</loc></url>\n"
    "  <url><loc>https://bitmesra.ac.in/about</loc></url>\n"
    "  <url><loc>https://bitmesra.ac.in/paper.pdf</loc></url>\n"
    "</urlset>\n"
)
SAMPLE_OUTLINKS = (
    "Source,Destination\n"
    "https://bitmesra.ac.in/,https://bitmesra.ac.in/academics\n"
    "https://bitmesra.ac.in/,https://bitmesra.ac.in/logo.png\n"
    "https://bitmesra.ac.in/,https://erp.bitmesra.ac.in/\n"
    "https://bitmesra.ac.in/,https://example.com/external\n"
)


def build_test_evidence(
    tmp_path: Path,
    *,
    sitemap: str | None = None,
    outlinks: str | None = None,
) -> Path:
    """Build a synthetic evidence directory containing the 5 required files."""
    evidence_dir = tmp_path / "recon_evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "sitemap.xml").write_text(
        sitemap if sitemap is not None else SAMPLE_SITEMAP,
        encoding="utf-8",
    )
    (evidence_dir / "all_outlinks.csv").write_text(
        outlinks if outlinks is not None else SAMPLE_OUTLINKS,
        encoding="utf-8",
    )
    (evidence_dir / "internal_all.csv").write_text("Source\n", encoding="utf-8")
    (evidence_dir / "external_all.csv").write_text("Source\n", encoding="utf-8")
    (evidence_dir / "list_mode_export.csv").write_text("Source\n", encoding="utf-8")
    return evidence_dir


@pytest.fixture
def test_env(tmp_path: Path):
    """Fixture providing temp database path, storage, evidence, and reports."""
    db_path = tmp_path / "test_discovery.db"
    storage_root = tmp_path / "snapshots"
    storage_root.mkdir(parents=True, exist_ok=True)
    evidence_dir = build_test_evidence(tmp_path)
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    return db_path, storage_root, evidence_dir, reports_dir


def make_mock_fetcher(
    handler: Callable[[httpx.Request], httpx.Response],
    *,
    live_network_enabled: bool = True,
) -> SafeFetcher:
    """Create a SafeFetcher configured with a MockTransport and fake clock."""
    transport = httpx.MockTransport(handler)
    config = FetchConfig(
        live_network_enabled=live_network_enabled,
        requests_per_second=0.5,
    )
    now = [0.0]

    def clock() -> float:
        return now[0]

    def sleep_fn(seconds: float) -> None:
        now[0] += seconds

    return SafeFetcher(
        config,
        transport=transport,
        clock=clock,
        sleep_fn=sleep_fn,
    )


# ======================================================================
# 1. CLI Safety & Flag Validation Tests
# ======================================================================


def test_discover_cli_without_live_exits_nonzero(test_env, capsys):
    """discover subcommand without --live exits nonzero before network construction."""
    db_path, storage_root, evidence_dir, reports_dir = test_env
    argv = [
        "discover",
        "--db",
        str(db_path),
        "--storage-root",
        str(storage_root),
        "--run-id",
        "discover-test-01",
        "--evidence-dir",
        str(evidence_dir),
        "--reports-dir",
        str(reports_dir),
    ]
    rc = main(argv)
    assert rc != 0
    captured = capsys.readouterr()
    assert "Live network activity is disabled by default" in captured.err
    assert "SAFETY CONFIG" in captured.out


def test_discover_cli_missing_evidence_dir(test_env, capsys):
    """discover subcommand with non-existent --evidence-dir exits 2."""
    db_path, storage_root, _, reports_dir = test_env
    non_existent = db_path.parent / "non_existent_evidence_dir"
    argv = [
        "discover",
        "--live",
        "--db",
        str(db_path),
        "--storage-root",
        str(storage_root),
        "--run-id",
        "discover-test-02",
        "--evidence-dir",
        str(non_existent),
        "--reports-dir",
        str(reports_dir),
    ]
    rc = main(argv)
    assert rc == 2
    captured = capsys.readouterr()
    assert "--evidence-dir does not exist or is not a directory" in captured.err


def test_discover_cli_non_positive_max_pages(test_env, capsys):
    """discover subcommand with 0 or negative --max-pages exits 2."""
    db_path, storage_root, evidence_dir, reports_dir = test_env
    for bad_val in ["0", "-10"]:
        argv = [
            "discover",
            "--live",
            "--db",
            str(db_path),
            "--storage-root",
            str(storage_root),
            "--run-id",
            "discover-test-03",
            "--evidence-dir",
            str(evidence_dir),
            "--reports-dir",
            str(reports_dir),
            "--max-pages-per-invocation",
            bad_val,
        ]
        rc = main(argv)
        assert rc == 2
        captured = capsys.readouterr()
        assert "--max-pages-per-invocation must be a positive integer" in captured.err


def test_discover_cli_invalid_run_id(test_env):
    """discover subcommand with invalid --run-id exits 2."""
    db_path, storage_root, evidence_dir, reports_dir = test_env
    for bad_id in ["run with spaces", "run/with/slash", ""]:
        argv = [
            "discover",
            "--live",
            "--db",
            str(db_path),
            "--storage-root",
            str(storage_root),
            "--run-id",
            bad_id,
            "--evidence-dir",
            str(evidence_dir),
            "--reports-dir",
            str(reports_dir),
        ]
        rc = main(argv)
        assert rc == 2


def test_discover_parser_defaults():
    """Verify default arguments for discover subcommand in build_parser."""
    parser = build_parser()
    args = parser.parse_args(
        [
            "discover",
            "--db",
            "test.db",
            "--storage-root",
            "snapshots",
            "--run-id",
            "disc-1",
            "--evidence-dir",
            "evidence",
            "--reports-dir",
            "reports",
        ]
    )
    assert args.max_pages_per_invocation == 500
    assert args.live is False
    assert args.seeds == []


# ======================================================================
# 2. Run-ID & DiscoveryConfig Validation (Blocker 2)
# ======================================================================


def test_validate_discovery_run_id_invariants():
    """Verify validate_discovery_run_id enforces exact smoke/snapshot invariants."""
    # Valid IDs
    assert validate_discovery_run_id("discover.2026-09-26") == "discover.2026-09-26"
    assert validate_discovery_run_id("disc-01") == "disc-01"
    assert validate_discovery_run_id("a" * 128) == "a" * 128

    # Invalid IDs
    for bad in [
        "",
        "_bad",
        "-bad",
        ".bad",
        "a" * 129,
        "foo/bar",
        "foo\\bar",
        ".",
        "..",
        "foo bar",
    ]:
        with pytest.raises(ValueError):
            validate_discovery_run_id(bad)


def test_discovery_config_type_and_boundary_checks(tmp_path: Path):
    """DiscoveryConfig validates live as bool and max_pages as positive non-bool int."""
    valid_args = {
        "live": True,
        "db_path": tmp_path / "test.db",
        "storage_root": tmp_path / "snapshots",
        "run_id": "disc-01",
        "evidence_dir": tmp_path / "evidence",
        "reports_dir": tmp_path / "reports",
        "max_pages_per_invocation": 500,
    }

    # Valid construction
    cfg = DiscoveryConfig(**valid_args)
    assert cfg.live is True
    assert cfg.max_pages_per_invocation == 500

    # Non-bool live rejected
    for bad_live in ["true", 1, 0, None]:
        with pytest.raises(ValueError, match="live must be a boolean"):
            DiscoveryConfig(**{**valid_args, "live": bad_live})

    # Non-int or non-positive max_pages rejected
    for bad_pages in [True, False, 0, -5, 10.5, "100"]:
        with pytest.raises(ValueError, match="max_pages_per_invocation"):
            DiscoveryConfig(**{**valid_args, "max_pages_per_invocation": bad_pages})


# ======================================================================
# 3. Classification Reconciliation Invariants (Blocker 1)
# ======================================================================


def test_reconciliation_never_reopens_safety_or_terminal_exclusions(tmp_path: Path):
    """Reconciliation excludes non-pages without reopening exclusions."""
    db_path = tmp_path / "rec_test.db"
    migrate(db_path)
    conn = connect_database(db_path)
    registry = RegistryRepository(conn)

    now = datetime.now(UTC)

    # 1. EXCLUDED internal PAGE with robots_disallowed -> remains EXCLUDED
    u1 = registry.register_url(
        raw_url="https://bitmesra.ac.in/robots-blocked-page",
        normalized_url="https://bitmesra.ac.in/robots-blocked-page",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )
    conn.execute(
        "UPDATE urls SET error_code = 'robots_disallowed' WHERE id = ?", (u1.id,)
    )

    # 2. EXCLUDED internal PAGE with scope_blocked -> remains EXCLUDED
    u2 = registry.register_url(
        raw_url="https://bitmesra.ac.in/scope-blocked-page",
        normalized_url="https://bitmesra.ac.in/scope-blocked-page",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )
    conn.execute("UPDATE urls SET error_code = 'scope_blocked' WHERE id = ?", (u2.id,))

    # 3. REVIEW_REQUIRED PAGE -> remains REVIEW_REQUIRED
    u3 = registry.register_url(
        raw_url="https://bitmesra.ac.in/review-page",
        normalized_url="https://bitmesra.ac.in/review-page",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.REVIEW_REQUIRED,
        seen_at=now,
    )

    # 4. FAILED_TERMINAL PAGE -> remains FAILED_TERMINAL
    u4 = registry.register_url(
        raw_url="https://bitmesra.ac.in/terminal-404-page",
        normalized_url="https://bitmesra.ac.in/terminal-404-page",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.FAILED_TERMINAL,
        seen_at=now,
    )

    # 5. FETCHED PAGE -> remains FETCHED
    u5 = registry.register_url(
        raw_url="https://bitmesra.ac.in/fetched-page",
        normalized_url="https://bitmesra.ac.in/fetched-page",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.FETCHED,
        seen_at=now,
    )

    # 6. PENDING DOCUMENT -> EXCLUDED
    u6 = registry.register_url(
        raw_url="https://bitmesra.ac.in/syllabus.pdf",
        normalized_url="https://bitmesra.ac.in/syllabus.pdf",
        classification=UrlClassification.UNKNOWN,
        crawl_state=CrawlState.PENDING,
        seen_at=now,
    )

    # 7. QUEUED ASSET -> EXCLUDED
    u7 = registry.register_url(
        raw_url="https://bitmesra.ac.in/banner.jpg",
        normalized_url="https://bitmesra.ac.in/banner.jpg",
        classification=UrlClassification.UNKNOWN,
        crawl_state=CrawlState.QUEUED,
        seen_at=now,
    )

    # 8. FAILED_RETRYABLE external/protected/non-page -> EXCLUDED
    u8 = registry.register_url(
        raw_url="https://erp.bitmesra.ac.in/portal",
        normalized_url="https://erp.bitmesra.ac.in/portal",
        classification=UrlClassification.UNKNOWN,
        crawl_state=CrawlState.FAILED_RETRYABLE,
        seen_at=now,
    )

    # 9. PENDING safe internal PAGE -> remains PENDING
    u9 = registry.register_url(
        raw_url="https://bitmesra.ac.in/safe-pending-page",
        normalized_url="https://bitmesra.ac.in/safe-pending-page",
        classification=UrlClassification.UNKNOWN,
        crawl_state=CrawlState.PENDING,
        seen_at=now,
    )
    conn.commit()

    reconcile_url_classifications(conn)

    rows = {
        r[0]: (r[1], r[2], r[3])
        for r in conn.execute(
            "SELECT id, classification, crawl_state, error_code FROM urls"
        ).fetchall()
    }

    # Assertions
    assert rows[u1.id] == ("page", "excluded", "robots_disallowed")
    assert rows[u2.id] == ("page", "excluded", "scope_blocked")
    assert rows[u3.id][:2] == ("page", "review_required")
    assert rows[u4.id][:2] == ("page", "failed_terminal")
    assert rows[u5.id][:2] == ("page", "fetched")
    assert rows[u6.id][:2] == ("document", "excluded")
    assert rows[u7.id][:2] == ("asset", "excluded")
    assert rows[u8.id][:2] == ("protected_service", "excluded")
    assert rows[u9.id][:2] == ("page", "pending")

    # Second pass is completely idempotent (0 further updates)
    assert reconcile_url_classifications(conn) == 0
    conn.close()


def test_reconciliation_protected_classification_recovery(tmp_path: Path):
    """CRAWL-017A: Reconciliation reopens safe internal false-protected pages
    to PENDING, corrects false-protected document/asset classifications while
    preserving EXCLUDED, leaves true protected rows EXCLUDED, and never reopens
    rows with durable errors or terminal/fetched states.
    """
    db_path = tmp_path / "rec_recovery_test.db"
    migrate(db_path)
    conn = connect_database(db_path)
    registry = RegistryRepository(conn)
    now = datetime.now(UTC)

    # 1. Recoverable false-protected page (safe internal, no fetch/status/error)
    # Expected: reopens to PENDING, classification -> PAGE
    u_rec = registry.register_url(
        raw_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate"
        ),
        normalized_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate"
        ),
        classification=UrlClassification.PROTECTED_SERVICE,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )

    # 2. False-protected document (ERP in PDF filename)
    # Expected: classification -> DOCUMENT, crawl_state remains EXCLUDED
    u_doc = registry.register_url(
        raw_url=(
            "https://bitmesra.ac.in/UploadedDocuments/adminexam/files/"
            "Guidelines%20for%20Evaluation%20of%20Answer%20Scripts%20and%20"
            "Uploading%20of%20Marks%20on%20ERP.pdf"
        ),
        normalized_url=(
            "https://bitmesra.ac.in/UploadedDocuments/adminexam/files/"
            "Guidelines%20for%20Evaluation%20of%20Answer%20Scripts%20and%20"
            "Uploading%20of%20Marks%20on%20ERP.pdf"
        ),
        classification=UrlClassification.PROTECTED_SERVICE,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )

    # 3. False-protected asset (Account in PNG filename)
    # Expected: classification -> ASSET, crawl_state remains EXCLUDED
    u_asset = registry.register_url(
        raw_url=(
            "https://bitmesra.ac.in/UploadedDocuments/pratyush_869/CardPage/images/"
            "Card_th91a27099df4a4b2d9c50d4cd897e7df2TI_Account_audit_report.png"
        ),
        normalized_url=(
            "https://bitmesra.ac.in/UploadedDocuments/pratyush_869/CardPage/images/"
            "Card_th91a27099df4a4b2d9c50d4cd897e7df2TI_Account_audit_report.png"
        ),
        classification=UrlClassification.PROTECTED_SERVICE,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )

    # 4. True protected service
    # Expected: remains PROTECTED_SERVICE and EXCLUDED
    u_true_prot = registry.register_url(
        raw_url="https://bitmesra.ac.in/account/login",
        normalized_url="https://bitmesra.ac.in/account/login",
        classification=UrlClassification.PROTECTED_SERVICE,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )

    # 5. False-protected page with durable error_code (e.g. robots_disallowed)
    # Expected: classification -> PAGE, but crawl_state remains EXCLUDED
    u_err = registry.register_url(
        raw_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate-blocked"
        ),
        normalized_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate-blocked"
        ),
        classification=UrlClassification.PROTECTED_SERVICE,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )
    conn.execute(
        "UPDATE urls SET error_code = 'robots_disallowed' WHERE id = ?", (u_err.id,)
    )

    # 6. False-protected page with fetch history (fetch_count > 0)
    # Expected: does NOT reopen, crawl_state remains EXCLUDED
    u_fetched_count = registry.register_url(
        raw_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate-fetched-count"
        ),
        normalized_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate-fetched-count"
        ),
        classification=UrlClassification.PROTECTED_SERVICE,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )
    conn.execute("UPDATE urls SET fetch_count = 1 WHERE id = ?", (u_fetched_count.id,))

    # 7. False-protected page with HTTP status
    # Expected: does NOT reopen, crawl_state remains EXCLUDED
    u_http_status = registry.register_url(
        raw_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate-status"
        ),
        normalized_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate-status"
        ),
        classification=UrlClassification.PROTECTED_SERVICE,
        crawl_state=CrawlState.EXCLUDED,
        seen_at=now,
    )
    conn.execute("UPDATE urls SET http_status = 403 WHERE id = ?", (u_http_status.id,))

    # 8. Non-EXCLUDED states: FETCHED, REVIEW_REQUIRED, FAILED_TERMINAL
    # Expected: state never reopened to PENDING
    u_fetched = registry.register_url(
        raw_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate-fetched"
        ),
        normalized_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate-fetched"
        ),
        classification=UrlClassification.PROTECTED_SERVICE,
        crawl_state=CrawlState.FETCHED,
        seen_at=now,
    )
    u_review = registry.register_url(
        raw_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate-review"
        ),
        normalized_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate-review"
        ),
        classification=UrlClassification.PROTECTED_SERVICE,
        crawl_state=CrawlState.REVIEW_REQUIRED,
        seen_at=now,
    )
    u_term = registry.register_url(
        raw_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate-terminal"
        ),
        normalized_url=(
            "https://bitmesra.ac.in/show/recruitment/1/536/"
            "recruitment-on-a-contractual-basis-for-the-post-of-erp-associate-terminal"
        ),
        classification=UrlClassification.PROTECTED_SERVICE,
        crawl_state=CrawlState.FAILED_TERMINAL,
        seen_at=now,
    )
    conn.commit()

    # First reconciliation pass
    updates_count = reconcile_url_classifications(conn)
    assert updates_count > 0

    rows = {
        r[0]: (r[1], r[2])
        for r in conn.execute(
            "SELECT id, classification, crawl_state FROM urls"
        ).fetchall()
    }

    # Verify 8: reopens to PENDING
    assert rows[u_rec.id] == ("page", "pending")

    # Verify 9: document/asset updated but remain EXCLUDED
    assert rows[u_doc.id] == ("document", "excluded")
    assert rows[u_asset.id] == ("asset", "excluded")

    # Verify 10: true protected stays EXCLUDED
    assert rows[u_true_prot.id] == ("protected_service", "excluded")

    # Verify 11: durable error or fetch/status evidence prevents reopening
    assert rows[u_err.id] == ("page", "excluded")
    assert rows[u_fetched_count.id] == ("page", "excluded")
    assert rows[u_http_status.id] == ("page", "excluded")

    # Verify 12: terminal/fetched/review states never reopen
    assert rows[u_fetched.id] == ("page", "fetched")
    assert rows[u_review.id] == ("page", "review_required")
    assert rows[u_term.id] == ("page", "failed_terminal")

    # Verify 13: second pass is idempotent (0 updates)
    assert reconcile_url_classifications(conn) == 0
    conn.close()


# ======================================================================
# 4. Recon Import Review Issues Preservation in Reports (Blocker 3)
# ======================================================================


def test_recon_import_review_issues_preserved_in_gate3_reports(tmp_path: Path):
    """malformed_review.csv captures DB review rows and recon issues."""
    db_path = tmp_path / "review_issues_test.db"
    migrate(db_path)
    conn = connect_database(db_path)
    registry = RegistryRepository(conn)

    now = datetime.now(UTC)
    # DB URL in review_required
    registry.register_url(
        raw_url="https://bitmesra.ac.in/db-review",
        normalized_url="https://bitmesra.ac.in/db-review",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.REVIEW_REQUIRED,
        seen_at=now,
    )

    # Ingest synthetic recon review issues (e.g. malformed sitemap and outlinks)
    review_issues = (
        ReconImportIssue(
            source_file="sitemap.xml",
            source_ref="sitemap.xml:record:42",
            raw_url="http://invalid url with spaces/",
            warnings=("malformed_url_syntax", "insecure_scheme"),
            suggested_repair="https://invalid%20url%20with%20spaces/",
        ),
        ReconImportIssue(
            source_file="all_outlinks.csv",
            source_ref="all_outlinks.csv:row:108",
            raw_url="javascript:void(0)",
            warnings=("unsupported_scheme",),
            suggested_repair=None,
        ),
    )

    report_gen = DiscoveryReportGenerator(
        conn,
        include_gate3=True,
        recon_review_issues=review_issues,
    )
    bundle1 = report_gen.generate_reports()

    assert bundle1.malformed_review_csv is not None
    reader = csv.DictReader(bundle1.malformed_review_csv.splitlines())
    rows = list(reader)

    # Check 12-column header
    expected_cols = [
        "record_kind",
        "url_id",
        "source_file",
        "source_ref",
        "raw_url",
        "normalized_url",
        "crawl_state",
        "classification",
        "warnings",
        "suggested_repair",
        "error_code",
        "error_detail",
    ]
    assert reader.fieldnames == expected_cols

    # Should have 3 rows: 1 db_url + 2 recon_import_issue
    assert len(rows) == 3

    db_rows = [r for r in rows if r["record_kind"] == "db_url"]
    recon_rows = [r for r in rows if r["record_kind"] == "recon_import_issue"]

    assert len(db_rows) == 1
    assert db_rows[0]["raw_url"] == "https://bitmesra.ac.in/db-review"
    assert db_rows[0]["crawl_state"] == "review_required"

    assert len(recon_rows) == 2
    # Verify exact raw text preservation
    raw_texts = [r["raw_url"] for r in recon_rows]
    assert "http://invalid url with spaces/" in raw_texts
    assert "javascript:void(0)" in raw_texts

    sitemap_issue = next(r for r in recon_rows if r["source_file"] == "sitemap.xml")
    assert sitemap_issue["source_ref"] == "sitemap.xml:record:42"
    assert sitemap_issue["suggested_repair"] == "https://invalid%20url%20with%20spaces/"
    assert "malformed_url_syntax" in sitemap_issue["warnings"]

    # Verify suggested repair was NOT registered in urls table
    url_count = conn.execute(
        "SELECT COUNT(*) FROM urls WHERE raw_url LIKE '%suggested%' "
        "OR raw_url LIKE '%invalid%'"
    ).fetchone()[0]
    assert url_count == 0

    # Verify repeated generation is byte-identical
    bundle2 = report_gen.generate_reports()
    assert bundle1.malformed_review_csv == bundle2.malformed_review_csv

    # Clean issues produces only DB rows
    clean_gen = DiscoveryReportGenerator(
        conn,
        include_gate3=True,
        recon_review_issues=(),
    )
    clean_bundle = clean_gen.generate_reports()
    clean_rows = list(
        csv.DictReader(clean_bundle.malformed_review_csv.splitlines())  # type: ignore
    )
    assert len(clean_rows) == 1
    assert clean_rows[0]["record_kind"] == "db_url"

    conn.close()


# ======================================================================
# 5. Offline Seed Inventory Survives Robots Outage (Blocker 4)
# ======================================================================


@pytest.mark.parametrize("status_code", [500, 403, 401, 429])
def test_offline_seed_inventory_survives_robots_http_error(test_env, status_code):
    """When robots has HTTP error, recon seeds are imported and reports written."""
    db_path, storage_root, evidence_dir, reports_dir = test_env

    def mock_handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(status_code, text="Robots Outage")
        return httpx.Response(200, text="Should not be reached")

    fetcher = make_mock_fetcher(mock_handler)
    config = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id=f"disc-robots-{status_code}",
        evidence_dir=evidence_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )
    summary = DiscoveryOrchestrator(config, fetcher=fetcher).run()

    # Zero content fetches attempted
    assert summary.content_attempts_this_invocation == 0
    assert summary.successful_html_snapshots == 0
    assert "Robots stop condition" in summary.stop_reason

    # BUT recon seeds and homepage were safely imported in DB offline
    conn = connect_database(db_path)
    total_urls = conn.execute("SELECT COUNT(*) FROM urls").fetchone()[0]
    assert total_urls > 0

    # Gate 3 reports were generated using the offline inventory
    summary_path = reports_dir / "summary.json"
    assert summary_path.exists()
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    assert data["total_urls"] == total_urls
    conn.close()


def test_offline_seed_inventory_survives_robots_transport_failure(test_env):
    """When robots fails transport, recon seeds are imported and reports written."""
    db_path, storage_root, evidence_dir, reports_dir = test_env

    def mock_handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            raise httpx.ConnectError("Connection refused")
        return httpx.Response(200, text="Should not be reached")

    fetcher = make_mock_fetcher(mock_handler)
    config = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-robots-transport",
        evidence_dir=evidence_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )
    summary = DiscoveryOrchestrator(config, fetcher=fetcher).run()

    assert summary.content_attempts_this_invocation == 0
    assert "Robots stop condition" in summary.stop_reason

    conn = connect_database(db_path)
    total_urls = conn.execute("SELECT COUNT(*) FROM urls").fetchone()[0]
    assert total_urls > 0

    summary_path = reports_dir / "summary.json"
    assert summary_path.exists()
    conn.close()


# ======================================================================
# 6. Discovery Orchestrator & Seed Union Crawl
# ======================================================================


def test_discovery_orchestrator_seed_union_and_crawl(test_env):
    """Test seed union import, non-page exclusion, child link discovery, and reports."""
    db_path, storage_root, evidence_dir, reports_dir = test_env

    def mock_handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        elif url_str == "https://bitmesra.ac.in/":
            html = """
            <html><body>
                <a href="/about">About Us</a>
                <a href="/catalog.pdf">Download Catalog</a>
                <a href="/contact">Contact</a>
            </body></html>
            """
            return httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=utf-8"},
                text=html,
            )
        elif url_str == "https://bitmesra.ac.in/about":
            html = (
                '<html><body><a href="https://external.org">External</a></body></html>'
            )
            return httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=utf-8"},
                text=html,
            )
        elif url_str in (
            "https://bitmesra.ac.in/academics",
            "https://bitmesra.ac.in/contact",
        ):
            return httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=utf-8"},
                text="<html><body>Hello</body></html>",
            )
        else:
            return httpx.Response(404, text="Not Found")

    fetcher = make_mock_fetcher(mock_handler)
    config = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-run-union-01",
        evidence_dir=evidence_dir,
        reports_dir=reports_dir,
        seeds=("https://bitmesra.ac.in/extra-seed",),
        max_pages_per_invocation=50,
    )
    orchestrator = DiscoveryOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    assert summary.queue_exhausted is True
    assert summary.content_attempts_this_invocation > 0
    assert summary.successful_html_snapshots > 0

    conn = connect_database(db_path)

    # Homepage was registered with HOMEPAGE_MANUAL_SEED
    hp_disc = conn.execute(
        "SELECT source_type FROM discoveries WHERE url_id = ("
        "SELECT id FROM urls WHERE normalized_url = 'https://bitmesra.ac.in/')"
    ).fetchall()
    disc_types = [r[0] for r in hp_disc]
    assert DiscoverySourceType.HOMEPAGE_MANUAL_SEED.value in disc_types

    # Extra seed was registered with MANUAL_REVIEW_SEED
    extra_disc = conn.execute(
        "SELECT source_type FROM discoveries WHERE "
        "discovered_raw_url = 'https://bitmesra.ac.in/extra-seed'"
    ).fetchone()
    assert extra_disc is not None
    assert extra_disc[0] == DiscoverySourceType.MANUAL_REVIEW_SEED.value

    # Verify recon seeds: paper.pdf and logo.png were marked EXCLUDED and NOT fetched
    pdf_row = conn.execute(
        "SELECT classification, crawl_state, fetch_count "
        "FROM urls WHERE raw_url LIKE '%paper.pdf%'"
    ).fetchone()
    assert pdf_row is not None
    assert pdf_row[0] == "document"
    assert pdf_row[1] == "excluded"
    assert pdf_row[2] == 0

    png_row = conn.execute(
        "SELECT classification, crawl_state, fetch_count "
        "FROM urls WHERE raw_url LIKE '%logo.png%'"
    ).fetchone()
    assert png_row is not None
    assert png_row[0] == "asset"
    assert png_row[1] == "excluded"
    assert png_row[2] == 0

    # Protected service and external link were marked EXCLUDED and NOT fetched
    erp_row = conn.execute(
        "SELECT classification, crawl_state, fetch_count "
        "FROM urls WHERE raw_url LIKE '%erp.bitmesra.ac.in%'"
    ).fetchone()
    assert erp_row is not None
    assert erp_row[0] == "protected_service"
    assert erp_row[1] == "excluded"
    assert erp_row[2] == 0

    ext_row = conn.execute(
        "SELECT classification, crawl_state, fetch_count "
        "FROM urls WHERE raw_url LIKE '%example.com%'"
    ).fetchone()
    assert ext_row is not None
    assert ext_row[0] == "external_reference"
    assert ext_row[1] == "excluded"
    assert ext_row[2] == 0

    # Newly discovered child links:
    # /catalog.pdf from HTML was classified as document, excluded, fetch_count 0
    cat_row = conn.execute(
        "SELECT classification, crawl_state, fetch_count "
        "FROM urls WHERE raw_url LIKE '%catalog.pdf%'"
    ).fetchone()
    assert cat_row is not None
    assert cat_row[0] == "document"
    assert cat_row[1] == "excluded"
    assert cat_row[2] == 0

    conn.close()

    # Verify all 13 Gate 3 reports were created
    expected_reports = [
        "summary.json",
        "statuses.csv",
        "route_families.csv",
        "failures.csv",
        "documents.csv",
        "assets.csv",
        "external_hosts.csv",
        "protected_services.csv",
        "malformed_review.csv",
        "template_junk_candidates.csv",
        "unfetched_candidates.csv",
        "provenance_completeness.csv",
        "discovered_urls.csv",
    ]
    for filename in expected_reports:
        report_file = reports_dir / filename
        assert report_file.exists(), f"Missing Gate 3 report: {filename}"
        assert report_file.stat().st_size > 0

    summary_json_path = reports_dir / "summary.json"
    with summary_json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    assert "asset_count" in data
    assert "protected_service_count" in data
    assert "provenance_missing_count" in data
    assert "unfetched_candidate_count" in data
    assert data["provenance_missing_count"] == 0


# ======================================================================
# 7. Bounded Invocation, Pause/Resume, and Retry Deferral
# ======================================================================


def test_discovery_bounded_invocation_pause_and_resume(test_env):
    """Test that max-pages limits invocation and subsequent run resumes cleanly."""
    db_path, storage_root, evidence_dir, reports_dir = test_env

    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url><loc>https://bitmesra.ac.in/</loc></url>\n"
        "  <url><loc>https://bitmesra.ac.in/page1</loc></url>\n"
        "  <url><loc>https://bitmesra.ac.in/page2</loc></url>\n"
        "</urlset>\n"
    )
    outlinks = "Source,Destination\n"
    ev_dir = build_test_evidence(test_env[0].parent, sitemap=sitemap, outlinks=outlinks)

    def mock_handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"Content-Type": "text/html; charset=utf-8"},
            text="<html><body>Hello</body></html>",
        )

    fetcher1 = make_mock_fetcher(mock_handler)
    config1 = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-bounded-01",
        evidence_dir=ev_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=1,
    )
    orchestrator1 = DiscoveryOrchestrator(config1, fetcher=fetcher1)
    summary1 = orchestrator1.run()

    assert summary1.content_attempts_this_invocation == 1
    assert summary1.queue_exhausted is False
    assert summary1.stop_reason == "Reached max pages limit (1)"

    fetcher2 = make_mock_fetcher(mock_handler)
    config2 = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-bounded-01",
        evidence_dir=ev_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )
    orchestrator2 = DiscoveryOrchestrator(config2, fetcher=fetcher2)
    summary2 = orchestrator2.run()

    assert summary2.queue_exhausted is True
    assert summary2.content_attempts_this_invocation == 2
    assert summary2.fetched == 3


def test_retryable_failure_deferred_to_subsequent_invocation(test_env):
    """5xx error is marked FAILED_RETRYABLE; retried on subsequent run."""
    db_path, storage_root, evidence_dir, reports_dir = test_env

    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url><loc>https://bitmesra.ac.in/</loc></url>\n"
        "</urlset>\n"
    )
    ev_dir = build_test_evidence(
        test_env[0].parent,
        sitemap=sitemap,
        outlinks="Source,Destination\n",
    )

    def handler_fail(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(500, text="Server Error")

    fetcher_fail = make_mock_fetcher(handler_fail)
    config1 = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-retry-01",
        evidence_dir=ev_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )
    summary1 = DiscoveryOrchestrator(config1, fetcher=fetcher_fail).run()

    assert summary1.content_attempts_this_invocation == 1
    assert summary1.failed_retryable == 1
    assert summary1.queue_exhausted is False

    def handler_ok(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"Content-Type": "text/html; charset=utf-8"},
            text="<html><body>Recovered</body></html>",
        )

    fetcher_ok = make_mock_fetcher(handler_ok)
    config2 = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-retry-01",
        evidence_dir=ev_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )
    summary2 = DiscoveryOrchestrator(config2, fetcher=fetcher_ok).run()

    assert summary2.fetched == 1
    assert summary2.failed_retryable == 0
    assert summary2.queue_exhausted is True


def test_discovery_persistent_500_exhaustion(test_env):
    """17-19. Persistent 500 across 3 invocations exhausts on 4th invocation:

    - fetch_count reaches 3 across 3 failed invocations
    - 4th invocation: URL becomes review_required without being fetched
    - failed_retryable becomes 0, review_required incremented
    - queue_exhausted becomes True when only remaining nonterminal work was at budget
    """
    db_path, storage_root, evidence_dir, reports_dir = test_env

    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url><loc>https://bitmesra.ac.in/</loc></url>\n"
        "</urlset>\n"
    )
    ev_dir = build_test_evidence(
        test_env[0].parent,
        sitemap=sitemap,
        outlinks="Source,Destination\n",
    )

    content_calls: list[str] = []

    def handler_fail(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        content_calls.append(url_str)
        return httpx.Response(500, text="Persistent 500 Error")

    config = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-exhaust-01",
        evidence_dir=ev_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )

    # Invocations 1, 2, 3: fail with 500
    for i in range(1, 4):
        summary = DiscoveryOrchestrator(
            config, fetcher=make_mock_fetcher(handler_fail)
        ).run()
        assert summary.content_attempts_this_invocation == 1
        assert summary.failed_retryable == 1
        assert summary.review_required == 0
        assert summary.queue_exhausted is False
        assert len(content_calls) == i

    # Invocation 4: startup exhaustion moves it to review_required
    summary4 = DiscoveryOrchestrator(
        config, fetcher=make_mock_fetcher(handler_fail)
    ).run()
    assert summary4.content_attempts_this_invocation == 0
    assert len(content_calls) == 3  # not called in 4th invocation
    assert summary4.failed_retryable == 0
    assert summary4.review_required == 1
    assert summary4.queue_exhausted is True

    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count, error_code, error_detail FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/'"
        ).fetchone()
        assert row[0] == "review_required"
        assert row[1] == 3
        assert row[2] == "retry_exhausted"
        assert "budget=3" in row[3]
        assert "after 3 scheduler claims" in row[3]
    finally:
        conn.close()


def test_discovery_retryable_at_fetch_count_2_recovers(test_env):
    """20. A retryable row at fetch_count=2 is attempted and recovers."""
    db_path, storage_root, evidence_dir, reports_dir = test_env

    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url><loc>https://bitmesra.ac.in/</loc></url>\n"
        "</urlset>\n"
    )
    ev_dir = build_test_evidence(
        test_env[0].parent,
        sitemap=sitemap,
        outlinks="Source,Destination\n",
    )

    def handler_fail(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(500, text="Fail")

    config = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-recover-count2",
        evidence_dir=ev_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )

    # Invocations 1 and 2: fail
    DiscoveryOrchestrator(config, fetcher=make_mock_fetcher(handler_fail)).run()
    summary2 = DiscoveryOrchestrator(
        config, fetcher=make_mock_fetcher(handler_fail)
    ).run()
    assert summary2.failed_retryable == 1

    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/'"
        ).fetchone()
        assert row == ("failed_retryable", 2)
    finally:
        conn.close()

    # Invocation 3: recovers successfully
    def handler_ok(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"Content-Type": "text/html; charset=utf-8"},
            text="<html><body>Recovered on claim 3</body></html>",
        )

    summary3 = DiscoveryOrchestrator(
        config, fetcher=make_mock_fetcher(handler_ok)
    ).run()
    assert summary3.content_attempts_this_invocation == 1
    assert summary3.fetched == 1
    assert summary3.failed_retryable == 0
    assert summary3.queue_exhausted is True

    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/'"
        ).fetchone()
        assert row == ("fetched", 3)
    finally:
        conn.close()


def test_discovery_interrupted_fetching_at_budget_exhausts(test_env):
    """21. Interrupted FETCHING row at budget recovers to FAILED_RETRYABLE,

    then startup exhaustion transitions it to REVIEW_REQUIRED instead of requeueing.
    """
    db_path, storage_root, evidence_dir, reports_dir = test_env

    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url><loc>https://bitmesra.ac.in/</loc></url>\n"
        "</urlset>\n"
    )
    ev_dir = build_test_evidence(
        test_env[0].parent,
        sitemap=sitemap,
        outlinks="Source,Destination\n",
    )

    migrate(db_path)
    conn = connect_database(db_path)
    try:
        conn.execute(
            "INSERT INTO urls (raw_url, normalized_url, scheme, host, path, query, "
            "classification, crawl_state, fetch_count, first_seen_at, last_seen_at) "
            "VALUES ('https://bitmesra.ac.in/', 'https://bitmesra.ac.in/', 'https', "
            "'bitmesra.ac.in', '/', '', 'page', 'fetching', 3, "
            "'2026-09-26T12:00:00Z', '2026-09-26T12:00:00Z')"
        )
        conn.commit()
    finally:
        conn.close()

    content_called = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal content_called
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        content_called = True
        return httpx.Response(200, text="<html><body>ok</body></html>")

    config = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-interrupted-exhaust",
        evidence_dir=ev_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )

    summary = DiscoveryOrchestrator(config, fetcher=make_mock_fetcher(handler)).run()

    assert content_called is False
    assert summary.content_attempts_this_invocation == 0
    assert summary.failed_retryable == 0
    assert summary.review_required == 1
    assert summary.queue_exhausted is True

    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count, error_code FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/'"
        ).fetchone()
        assert row == ("review_required", 3, "retry_exhausted")
    finally:
        conn.close()


def test_interruption_ctrl_c_exits_130_and_recovers(test_env):
    """KeyboardInterrupt during fetch is caught and state recovered on next run."""
    db_path, storage_root, evidence_dir, reports_dir = test_env

    def handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        raise KeyboardInterrupt()

    fetcher = make_mock_fetcher(handler)
    config = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-interrupt-01",
        evidence_dir=evidence_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )
    orch = DiscoveryOrchestrator(config, fetcher=fetcher)

    with pytest.raises(KeyboardInterrupt):
        orch.run()

    conn = connect_database(db_path)
    fetching_count = conn.execute(
        "SELECT COUNT(*) FROM urls WHERE crawl_state = 'fetching'"
    ).fetchone()[0]
    assert fetching_count == 1
    conn.close()

    def working_handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"Content-Type": "text/html; charset=utf-8"},
            text="<html><body>Recovered</body></html>",
        )

    working_fetcher = make_mock_fetcher(working_handler)
    config_recovery = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-interrupt-01",
        evidence_dir=evidence_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )
    summary = DiscoveryOrchestrator(config_recovery, fetcher=working_fetcher).run()
    assert summary.fetched >= 1

    conn = connect_database(db_path)
    rem_fetching = conn.execute(
        "SELECT COUNT(*) FROM urls WHERE crawl_state = 'fetching'"
    ).fetchone()[0]
    assert rem_fetching == 0
    conn.close()


def test_provenance_completeness_detects_orphan_url(tmp_path: Path):
    """Test that provenance_completeness.csv detects URLs without discovery records."""
    db_path = tmp_path / "orphan_test.db"
    migrate(db_path)
    conn = connect_database(db_path)
    registry = RegistryRepository(conn)

    now = datetime.now(UTC)
    rec1 = registry.register_url(
        raw_url="https://bitmesra.ac.in/",
        normalized_url="https://bitmesra.ac.in/",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.PENDING,
        seen_at=now,
    )
    registry.record_discovery(
        url_id=rec1.id,
        source_type=DiscoverySourceType.HOMEPAGE_MANUAL_SEED,
        discovered_raw_url="https://bitmesra.ac.in/",
        discovered_at=now,
    )

    registry.register_url(
        raw_url="https://bitmesra.ac.in/orphan",
        normalized_url="https://bitmesra.ac.in/orphan",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.PENDING,
        seen_at=now,
    )

    report_gen = DiscoveryReportGenerator(conn, include_gate3=True)
    bundle = report_gen.generate_reports()

    summary_data = json.loads(bundle.summary_json)
    assert summary_data["provenance_missing_count"] == 1

    assert bundle.provenance_completeness_csv is not None
    reader = csv.DictReader(bundle.provenance_completeness_csv.splitlines())
    rows = list(reader)
    assert len(rows) == 1
    assert rows[0]["raw_url"] == "https://bitmesra.ac.in/orphan"
    assert rows[0]["discovery_count"] == "0"

    conn.close()


def test_discovery_redirect_destination_handling(test_env):
    """Redirect response (301/302) registers destination with REDIRECT_DESTINATION."""
    db_path, storage_root, evidence_dir, reports_dir = test_env

    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url><loc>https://bitmesra.ac.in/old-page</loc></url>\n"
        "</urlset>\n"
    )
    ev_dir = build_test_evidence(
        test_env[0].parent,
        sitemap=sitemap,
        outlinks="Source,Destination\n",
    )

    def mock_handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        elif url_str == "https://bitmesra.ac.in/old-page":
            return httpx.Response(
                301,
                headers={"Location": "/new-page"},
                text="Redirecting",
            )
        elif url_str == "https://bitmesra.ac.in/new-page":
            return httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=utf-8"},
                text="<html><body>Target Page</body></html>",
            )
        return httpx.Response(404, text="Not Found")

    fetcher = make_mock_fetcher(mock_handler)
    config = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-redirect-01",
        evidence_dir=ev_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )
    summary = DiscoveryOrchestrator(config, fetcher=fetcher).run()
    assert summary.queue_exhausted is True

    conn = connect_database(db_path)
    row = conn.execute(
        "SELECT url_id, source_type, discovered_raw_url FROM discoveries "
        "WHERE source_type = 'redirect_destination'"
    ).fetchone()
    assert row is not None
    assert row[1] == DiscoverySourceType.REDIRECT_DESTINATION.value
    assert row[2] == "/new-page"

    urls = [r[0] for r in conn.execute("SELECT normalized_url FROM urls").fetchall()]
    assert "https://bitmesra.ac.in/old-page" in urls
    assert "https://bitmesra.ac.in/new-page" in urls
    conn.close()


def test_discovery_link_graph_recorded(test_env):
    """Link graph edges are recorded between source and destination pages."""
    db_path, storage_root, evidence_dir, reports_dir = test_env

    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url><loc>https://bitmesra.ac.in/parent</loc></url>\n"
        "</urlset>\n"
    )
    ev_dir = build_test_evidence(
        test_env[0].parent,
        sitemap=sitemap,
        outlinks="Source,Destination\n",
    )

    def mock_handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        elif url_str == "https://bitmesra.ac.in/parent":
            html = '<html><body><a href="/child">Child Page</a></body></html>'
            return httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=utf-8"},
                text=html,
            )
        elif url_str == "https://bitmesra.ac.in/child":
            return httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=utf-8"},
                text="<html><body>Child</body></html>",
            )
        return httpx.Response(404, text="Not Found")

    fetcher = make_mock_fetcher(mock_handler)
    config = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-linkgraph-01",
        evidence_dir=ev_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )
    summary = DiscoveryOrchestrator(config, fetcher=fetcher).run()
    assert summary.queue_exhausted is True

    conn = connect_database(db_path)
    edge = conn.execute(
        "SELECT source_url_id, destination_url_id, is_internal FROM links"
    ).fetchone()
    assert edge is not None
    assert edge[2] == 1
    conn.close()


def test_discovery_robots_disallow_all_excludes_content(test_env):
    """When robots.txt disallows all paths, content URLs become excluded."""
    db_path, storage_root, evidence_dir, reports_dir = test_env

    def mock_handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /\n")
        return httpx.Response(200, text="Should not be reached")

    fetcher = make_mock_fetcher(mock_handler)
    config = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-robots-disallow-01",
        evidence_dir=evidence_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )
    summary = DiscoveryOrchestrator(config, fetcher=fetcher).run()
    assert summary.fetched == 0
    assert summary.successful_html_snapshots == 0
    assert summary.queue_exhausted is True

    conn = connect_database(db_path)
    blocked = conn.execute(
        "SELECT COUNT(*) FROM urls WHERE error_code = 'robots_disallowed'"
    ).fetchone()[0]
    assert blocked > 0
    conn.close()

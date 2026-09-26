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
from bit_crawler.discovery.models import DiscoveryConfig
from bit_crawler.discovery.orchestrator import DiscoveryOrchestrator
from bit_crawler.discovery.reconciliation import reconcile_url_classifications
from bit_crawler.http.fetcher import SafeFetcher
from bit_crawler.http.models import FetchConfig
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
# 2. Classification Reconciliation Unit Tests
# ======================================================================


def test_reconciliation_excludes_non_pages(tmp_path: Path):
    """reconcile_url_classifications moves non-pages to EXCLUDED."""
    db_path = tmp_path / "rec_test.db"
    migrate(db_path)
    conn = connect_database(db_path)
    registry = RegistryRepository(conn)

    now = datetime.now(UTC)
    test_urls = [
        ("https://bitmesra.ac.in/", UrlClassification.UNKNOWN, CrawlState.PENDING),
        ("https://bitmesra.ac.in/about", UrlClassification.UNKNOWN, CrawlState.PENDING),
        (
            "https://bitmesra.ac.in/paper.pdf",
            UrlClassification.UNKNOWN,
            CrawlState.PENDING,
        ),
        (
            "https://bitmesra.ac.in/style.css",
            UrlClassification.UNKNOWN,
            CrawlState.PENDING,
        ),
        ("https://erp.bitmesra.ac.in/", UrlClassification.UNKNOWN, CrawlState.PENDING),
        (
            "https://example.com/external",
            UrlClassification.UNKNOWN,
            CrawlState.PENDING,
        ),
        (
            "https://bitmesra.ac.in/view.php?id=1",
            UrlClassification.PAGE,
            CrawlState.FETCHED,
        ),
    ]

    for raw, cls, state in test_urls:
        registry.register_url(
            raw_url=raw,
            normalized_url=raw,
            classification=cls,
            crawl_state=state,
            seen_at=now,
        )

    reconciled = reconcile_url_classifications(conn)
    assert reconciled >= 4

    rows = conn.execute(
        "SELECT raw_url, classification, crawl_state FROM urls ORDER BY id ASC"
    ).fetchall()
    by_url = {r[0]: (r[1], r[2]) for r in rows}

    assert by_url["https://bitmesra.ac.in/"] == ("page", "pending")
    assert by_url["https://bitmesra.ac.in/about"] == ("page", "pending")
    assert by_url["https://bitmesra.ac.in/paper.pdf"] == ("document", "excluded")
    assert by_url["https://bitmesra.ac.in/style.css"] == ("asset", "excluded")
    assert by_url["https://erp.bitmesra.ac.in/"] == ("protected_service", "excluded")
    assert by_url["https://example.com/external"] == (
        "external_reference",
        "excluded",
    )
    assert by_url["https://bitmesra.ac.in/view.php?id=1"] == ("page", "fetched")

    assert reconcile_url_classifications(conn) == 0
    conn.close()


# ======================================================================
# 3. Discovery Orchestrator & Seed Union Tests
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

    # Verify summary.json structure
    summary_json_path = reports_dir / "summary.json"
    with summary_json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    assert "asset_count" in data
    assert "protected_service_count" in data
    assert "provenance_missing_count" in data
    assert "unfetched_candidate_count" in data
    assert data["provenance_missing_count"] == 0

    # Verify provenance_completeness.csv has only header (zero missing provenance)
    prov_file = reports_dir / "provenance_completeness.csv"
    lines = prov_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1


# ======================================================================
# 4. Bounded Invocation & Pause/Resume Durability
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
    # Invocation 1: Limit to 1 page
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

    # Invocation 2: Resume with same db and run_id, limit 10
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


# ======================================================================
# 5. Retryable Failure Deferral & Interruption Tests
# ======================================================================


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

    # First run returns 500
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

    # Second run: Server recovered, returns 200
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

    # Verify that the URL state was left in FETCHING when interrupted
    conn = connect_database(db_path)
    fetching_count = conn.execute(
        "SELECT COUNT(*) FROM urls WHERE crawl_state = 'fetching'"
    ).fetchone()[0]
    assert fetching_count == 1
    conn.close()

    # Next run with working fetcher recovers the interrupted URL and completes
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


# ======================================================================
# 6. Provenance Completeness & Missing Provenance Report Flagging
# ======================================================================


def test_provenance_completeness_detects_orphan_url(tmp_path: Path):
    """Test that provenance_completeness.csv detects URLs without discovery records."""
    db_path = tmp_path / "orphan_test.db"
    migrate(db_path)
    conn = connect_database(db_path)
    registry = RegistryRepository(conn)

    now = datetime.now(UTC)
    # Insert normal URL with discovery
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

    # Insert an orphan URL with NO discovery record
    registry.register_url(
        raw_url="https://bitmesra.ac.in/orphan",
        normalized_url="https://bitmesra.ac.in/orphan",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.PENDING,
        seen_at=now,
    )

    report_gen = DiscoveryReportGenerator(conn, include_gate3=True)
    bundle = report_gen.generate_reports()

    # summary.json must show provenance_missing_count == 1
    summary_data = json.loads(bundle.summary_json)
    assert summary_data["provenance_missing_count"] == 1

    # provenance_completeness.csv must list orphan URL
    assert bundle.provenance_completeness_csv is not None
    reader = csv.DictReader(bundle.provenance_completeness_csv.splitlines())
    rows = list(reader)
    assert len(rows) == 1
    assert rows[0]["raw_url"] == "https://bitmesra.ac.in/orphan"
    assert rows[0]["discovery_count"] == "0"

    conn.close()


# ======================================================================
# 7. Additional Edge Cases: Redirects, Link Graph, and End-to-End CLI
# ======================================================================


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


def test_discovery_robots_500_halts_before_content(test_env):
    """When robots.txt returns 500, crawl halts before any content fetch attempt."""
    db_path, storage_root, evidence_dir, reports_dir = test_env

    def mock_handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if url_str == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(500, text="Server Error")
        return httpx.Response(200, text="Should not be reached")

    fetcher = make_mock_fetcher(mock_handler)
    config = DiscoveryConfig(
        live=True,
        db_path=db_path,
        storage_root=storage_root,
        run_id="disc-robots-halt-01",
        evidence_dir=evidence_dir,
        reports_dir=reports_dir,
        max_pages_per_invocation=10,
    )
    summary = DiscoveryOrchestrator(config, fetcher=fetcher).run()
    assert summary.content_attempts_this_invocation == 0
    assert "Robots stop condition" in summary.stop_reason

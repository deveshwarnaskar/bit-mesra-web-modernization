"""Comprehensive unit tests for the controlled smoke crawl CLI and
orchestrator (CRAWL-016).

All tests execute strictly offline using httpx.MockTransport with ZERO live networking.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from bit_crawler.cli import build_parser, main
from bit_crawler.db.connection import connect_database
from bit_crawler.db.migrations import migrate
from bit_crawler.http.fetcher import SafeFetcher
from bit_crawler.http.models import (
    CaseInsensitiveMapping,
    FetchConfig,
    FetchResult,
)
from bit_crawler.registry.enums import (
    CrawlState,
    DiscoverySourceType,
    UrlClassification,
)
from bit_crawler.registry.repository import RegistryRepository
from bit_crawler.registry.validation import (
    RegistryNotFoundError,
    RegistryValidationError,
)
from bit_crawler.scheduler.scheduler import CrawlScheduler
from bit_crawler.smoke.banner import format_safety_banner
from bit_crawler.smoke.models import (
    SmokeConfig,
)
from bit_crawler.smoke.orchestrator import SmokeOrchestrator
from bit_crawler.smoke.repository import SmokeObservationRepository
from bit_crawler.snapshots.store import SnapshotStore


@pytest.fixture
def temp_crawler_env(tmp_path: Path):
    """Fixture providing initialized temp database path and snapshot storage root."""
    db_path = tmp_path / "test_crawler.db"
    storage_root = tmp_path / "snapshots"
    storage_root.mkdir(parents=True, exist_ok=True)
    return db_path, storage_root


def make_mock_fetcher(
    handler,
    live_network_enabled: bool = True,
    requests_per_second: float = 0.5,
) -> SafeFetcher:
    """Create a SafeFetcher configured with a MockTransport."""
    transport = httpx.MockTransport(handler)
    config = FetchConfig(
        live_network_enabled=live_network_enabled,
        requests_per_second=requests_per_second,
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
# 1. CLI Safety & Configuration Validation (Tests 1-11)
# ======================================================================


def test_smoke_cli_without_live_exits_nonzero(temp_crawler_env, capsys, monkeypatch):
    """1. smoke command without --live exits nonzero before any transport call."""
    db_path, storage_root = temp_crawler_env
    argv = [
        "smoke",
        "--db",
        str(db_path),
        "--storage-root",
        str(storage_root),
        "--run-id",
        "smoke-001",
        "--seed",
        "https://bitmesra.ac.in/",
    ]
    exit_code = main(argv)
    assert exit_code != 0
    captured = capsys.readouterr()
    assert "LIVE NETWORK: disabled" in captured.out
    assert "Explicit --live flag is required" in captured.err


def test_smoke_config_max_urls_default_and_validation(temp_crawler_env):
    """2-6. --max-urls default is 50, reject 0, negative, >50 without allow-over-50."""
    db_path, storage_root = temp_crawler_env

    # 2. Default is 50
    cfg = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-001",
        seeds=("https://bitmesra.ac.in/",),
    )
    assert cfg.max_urls == 50

    # 3. Reject 0
    with pytest.raises(ValueError, match="positive"):
        SmokeConfig(
            db_path=db_path,
            storage_root=storage_root,
            run_id="smoke-001",
            seeds=("https://bitmesra.ac.in/",),
            max_urls=0,
        )

    # 4. Reject negative
    with pytest.raises(ValueError, match="positive"):
        SmokeConfig(
            db_path=db_path,
            storage_root=storage_root,
            run_id="smoke-001",
            seeds=("https://bitmesra.ac.in/",),
            max_urls=-10,
        )

    # 5. Reject >50 without allow-over-50
    with pytest.raises(ValueError, match="exceeds safety default of 50"):
        SmokeConfig(
            db_path=db_path,
            storage_root=storage_root,
            run_id="smoke-001",
            seeds=("https://bitmesra.ac.in/",),
            max_urls=51,
            allow_over_50=False,
        )

    # 6. Accept >50 with allow-over-50
    cfg_over = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-001",
        seeds=("https://bitmesra.ac.in/",),
        max_urls=100,
        allow_over_50=True,
    )
    assert cfg_over.max_urls == 100


def test_cli_max_urls_and_run_id_rejections(temp_crawler_env, capsys):
    """Test CLI argument parsing rejections for max-urls and run-id."""
    db_path, storage_root = temp_crawler_env

    # Reject max-urls = 0 via CLI
    code = main(
        [
            "smoke",
            "--db",
            str(db_path),
            "--storage-root",
            str(storage_root),
            "--run-id",
            "run1",
            "--seed",
            "https://bitmesra.ac.in/",
            "--max-urls",
            "0",
        ]
    )
    assert code == 2

    # Reject max-urls > 50 without flag via CLI
    code = main(
        [
            "smoke",
            "--db",
            str(db_path),
            "--storage-root",
            str(storage_root),
            "--run-id",
            "run1",
            "--seed",
            "https://bitmesra.ac.in/",
            "--max-urls",
            "55",
        ]
    )
    assert code == 2

    # Reject invalid run_id
    code = main(
        [
            "smoke",
            "--db",
            str(db_path),
            "--storage-root",
            str(storage_root),
            "--run-id",
            "../bad-run",
            "--seed",
            "https://bitmesra.ac.in/",
        ]
    )
    assert code == 2


def test_safety_banner_contents():
    """7-11. Effective safety configuration printed with all required constraints."""
    banner = format_safety_banner(live_enabled=True, max_urls=50)

    # 7. Safety config printed
    assert "CONTROLLED SMOKE CRAWL SAFETY CONFIG" in banner
    # 8. Allowed host fixed
    assert "ALLOWED HOST: bitmesra.ac.in" in banner
    assert "HOST ALIAS: www.bitmesra.ac.in -> bitmesra.ac.in" in banner
    # 9. Rate limit stated
    assert "REQUESTS/SECOND: 0.5" in banner
    # 10. Concurrency 1
    assert "CONCURRENCY: 1" in banner
    # 11. No POST/auth/cookie/JS options
    assert "METHODS: GET, HEAD" in banner
    assert "SMOKE METHOD: GET" in banner
    assert "AUTHENTICATION: false" in banner
    assert "COOKIES: disabled" in banner
    assert "FORM SUBMISSION: false" in banner
    assert "JAVASCRIPT: false" in banner
    assert "ROBOTS POLICY: required" in banner


def test_cli_parser_has_no_unsafe_options():
    """11. Verify parser exposes no POST/auth/cookies/JS flags."""
    parser = build_parser()
    smoke_subparser = parser._subparsers._group_actions[0].choices["smoke"]
    action_destinations = {action.dest for action in smoke_subparser._actions}
    forbidden = {"post", "auth", "cookie", "cookies", "javascript", "login"}
    assert action_destinations.isdisjoint(forbidden)


# ======================================================================
# 2. Robots Bootstrap (Tests 12-20)
# ======================================================================


def test_robots_fetched_before_first_content_page(temp_crawler_env):
    """12-13. Robots fetched before content; 200 allow permits content."""
    db_path, storage_root = temp_crawler_env
    requests_log: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        requests_log.append(url)
        if url == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"content-type": "text/html; charset=utf-8"},
            text="<html><body><p>Hello BIT</p></body></html>",
        )

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-robots",
        seeds=("https://bitmesra.ac.in/",),
        live=True,
        max_urls=1,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    assert requests_log[0] == "https://bitmesra.ac.in/robots.txt"
    assert "https://bitmesra.ac.in/" in requests_log[1:]
    assert summary.content_fetch_attempts == 1
    assert summary.successful_snapshots == 1


def test_robots_disallow_blocks_content(temp_crawler_env):
    """14. Robots Disallow blocks content."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /\n")
        return httpx.Response(200, text="<html><body>Disallowed</body></html>")

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-disallow",
        seeds=("https://bitmesra.ac.in/",),
        live=True,
        max_urls=1,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    # Content URL should be marked EXCLUDED due to robots
    assert summary.content_fetch_attempts == 1
    assert summary.successful_snapshots == 0
    assert summary.excluded_count >= 1


def test_robots_404_public_only(temp_crawler_env):
    """15. Robots 404/410 permits public content crawling."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(404, text="Not Found")
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>Public BIT</body></html>",
        )

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-404",
        seeds=("https://bitmesra.ac.in/",),
        live=True,
        max_urls=1,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    assert summary.content_fetch_attempts == 1
    assert summary.successful_snapshots == 1


@pytest.mark.parametrize("status_code", [401, 403, 429, 500, 503])
def test_robots_error_status_stops_before_content(temp_crawler_env, status_code):
    """16-18. Robots 401/403, 429, 5xx stops run before fetching any content."""
    db_path, storage_root = temp_crawler_env
    requests_log: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests_log.append(str(request.url))
        return httpx.Response(status_code, text="Error")

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id=f"smoke-robots-{status_code}",
        seeds=("https://bitmesra.ac.in/",),
        live=True,
        max_urls=5,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    # Only robots.txt was attempted; content fetches remained 0
    assert len(requests_log) == 1
    assert requests_log[0] == "https://bitmesra.ac.in/robots.txt"
    assert summary.content_fetch_attempts == 0
    assert "Robots stop condition" in summary.stop_reason


def test_robots_transport_failure_stops_before_content(temp_crawler_env):
    """19. Robots transport failure stops run before content."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Network unreachable")

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-robots-transport",
        seeds=("https://bitmesra.ac.in/",),
        live=True,
        max_urls=5,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    assert summary.content_fetch_attempts == 0
    assert "Robots stop condition" in summary.stop_reason


def test_robots_malformed_stops_before_content(temp_crawler_env):
    """20. Malformed robots stops before content."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        # Invalid directive causing syntax error in parser
        return httpx.Response(200, text="User-agent: *\nMalformed line without colon\n")

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-robots-malformed",
        seeds=("https://bitmesra.ac.in/",),
        live=True,
        max_urls=5,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    assert summary.content_fetch_attempts == 0
    assert "Robots stop condition" in summary.stop_reason


# ======================================================================
# 3. Queue & Resume State Machine (Tests 21-29)
# ======================================================================


def test_seed_provenance_and_duplicate_handling(temp_crawler_env):
    """21-22. Seed registers with provenance; duplicate does not duplicate URL."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>Homepage</body></html>",
        )

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-seeds",
        seeds=(
            "https://bitmesra.ac.in/",
            "https://bitmesra.ac.in/#duplicate",  # Duplicate normalized identity
            "https://bitmesra.ac.in/about",  # Additional manual seed
        ),
        live=True,
        max_urls=1,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    orchestrator.run()

    # Verify database directly
    conn = connect_database(db_path)
    reg = RegistryRepository(conn)
    urls = conn.execute("SELECT id, normalized_url FROM urls").fetchall()
    assert len(urls) == 2  # homepage and /about

    # Verify provenance
    home_rec = reg.get_url_by_normalized_url("https://bitmesra.ac.in/")
    about_rec = reg.get_url_by_normalized_url("https://bitmesra.ac.in/about")

    discoveries = conn.execute(
        "SELECT source_type FROM discoveries WHERE url_id = ?",
        (home_rec.id,),
    ).fetchall()
    source_types = [d[0] for d in discoveries]
    assert DiscoverySourceType.HOMEPAGE_MANUAL_SEED in source_types

    about_disc = conn.execute(
        "SELECT source_type FROM discoveries WHERE url_id = ?",
        (about_rec.id,),
    ).fetchall()
    assert about_disc[0][0] == DiscoverySourceType.MANUAL_REVIEW_SEED
    conn.close()


def test_lowest_id_order_and_bounded_stop_and_resume(temp_crawler_env):
    """23-28. Lowest-ID order, durable bounded stop, and resume."""
    db_path, storage_root = temp_crawler_env
    fetched_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        fetched_urls.append(url)
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text=f"<html><body>Page for {url}</body></html>",
        )

    fetcher = make_mock_fetcher(handler)

    # First run with max_urls=1
    config1 = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-run-resume",
        seeds=(
            "https://bitmesra.ac.in/",
            "https://bitmesra.ac.in/about",
        ),
        live=True,
        max_urls=1,
    )
    orch1 = SmokeOrchestrator(config1, fetcher=fetcher)
    summary1 = orch1.run()

    assert summary1.content_fetch_attempts == 1
    assert fetched_urls == ["https://bitmesra.ac.in/"]

    conn = connect_database(db_path)
    home_url = conn.execute(
        "SELECT crawl_state FROM urls WHERE normalized_url = 'https://bitmesra.ac.in/'"
    ).fetchone()[0]
    about_url = conn.execute(
        "SELECT crawl_state FROM urls WHERE normalized_url = 'https://bitmesra.ac.in/about'"
    ).fetchone()[0]
    assert home_url == "fetched"
    assert about_url in ("queued", "pending")
    conn.close()

    # Second run with max_urls=1 resumes and does not refetch homepage
    config2 = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-run-resume",
        seeds=(
            "https://bitmesra.ac.in/",
            "https://bitmesra.ac.in/about",
        ),
        live=True,
        max_urls=1,
    )
    orch2 = SmokeOrchestrator(config2, fetcher=fetcher)
    summary2 = orch2.run()

    assert summary2.content_fetch_attempts == 1
    assert fetched_urls == [
        "https://bitmesra.ac.in/",
        "https://bitmesra.ac.in/about",
    ]


def test_crash_recovery_of_interrupted_fetching(temp_crawler_env):
    """25-26. Interrupted FETCHING recovered to retryable and resumed."""
    db_path, storage_root = temp_crawler_env

    # Seed the DB with a URL in FETCHING state
    migrate(db_path)
    conn = connect_database(db_path)
    reg = RegistryRepository(conn)
    reg.register_url(
        "https://bitmesra.ac.in/interrupted",
        "https://bitmesra.ac.in/interrupted",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.PENDING,
    )
    sched = CrawlScheduler(conn)
    sched.queue_ready()
    claimed = sched.claim_next()
    assert claimed.crawl_state == CrawlState.FETCHING
    conn.close()

    # Recover interrupted fetch to retryable state, queue it, and fetch it.
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>Recovered</body></html>",
        )

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-recovery",
        seeds=("https://bitmesra.ac.in/",),
        live=True,
        max_urls=2,
    )
    orch = SmokeOrchestrator(config, fetcher=fetcher)
    orch.run()

    conn = connect_database(db_path)
    rec = conn.execute(
        "SELECT crawl_state, fetch_count FROM urls WHERE id = ?",
        (claimed.id,),
    ).fetchone()
    conn.close()
    assert rec[0] == "fetched"
    # Fetch count was 1 from initial claim, and 2 from recovery and re-claim
    assert rec[1] == 2


def test_fetch_count_increments_once_per_claim(temp_crawler_env):
    """29. fetch_count increments once per successful claim."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>Count test</body></html>",
        )

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-fetch-count",
        seeds=("https://bitmesra.ac.in/",),
        live=True,
        max_urls=1,
    )
    orch = SmokeOrchestrator(config, fetcher=fetcher)
    orch.run()

    conn = connect_database(db_path)
    count = conn.execute(
        "SELECT fetch_count FROM urls WHERE normalized_url = 'https://bitmesra.ac.in/'"
    ).fetchone()[0]
    conn.close()
    assert count == 1


# ======================================================================
# 4. Content, Snapshots & Link Discovery (Tests 30-43)
# ======================================================================


def test_html_snapshot_and_link_discovery(temp_crawler_env):
    """30-43. HTML snapshot, hash persistence, link extraction, duplicate anchors,

    and non-page exclusions (PDF, asset, external, protected, template junk, schemes).
    """
    db_path, storage_root = temp_crawler_env

    html_content = """<!DOCTYPE html>
    <html>
    <body>
        <!-- 32-34. Safe internal page link -->
        <a href="/admissions">Admissions</a>
        <!-- www host alias must remain an internal page identity -->
        <a href="https://www.bitmesra.ac.in/contact">Contact</a>
        <!-- 33. Duplicate anchor to test link graph preservation -->
        <a href="/admissions">Admissions</a>
        <!-- 35. PDF document -->
        <a href="/brochure.pdf">Download Brochure</a>
        <!-- 36-37. Assets -->
        <a href="/assets/logo.png">Logo</a>
        <a href="/style.css">Stylesheet</a>
        <!-- 38. JS script link -->
        <a href="/app.js">Script</a>
        <!-- 39-40. External reference & recognized service -->
        <a href="https://example.com/info">External Info</a>
        <a href="https://youtube.com/bitmesra">YouTube Channel</a>
        <!-- 41. Protected service -->
        <a href="/admin/login">Admin Login</a>
        <!-- 42. Template junk candidate -->
        <a href="/shop.html">Shop Details</a>
        <!-- 43. Non-web schemes -->
        <a href="mailto:info@bitmesra.ac.in">Email Us</a>
        <a href="tel:+916512275444">Call Us</a>
        <a href="javascript:void(0)">Do nothing</a>
    </body>
    </html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"content-type": "text/html; charset=utf-8"},
            text=html_content,
        )

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-links",
        seeds=("https://bitmesra.ac.in/",),
        live=True,
        max_urls=1,  # Only fetch homepage, do not fetch children
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    assert summary.successful_snapshots == 1

    # Verify snapshots on disk
    store = SnapshotStore(storage_root, run_id="smoke-links")
    conn = connect_database(db_path)
    home_row = conn.execute(
        "SELECT content_hash FROM urls WHERE normalized_url = 'https://bitmesra.ac.in/'"
    ).fetchone()
    content_hash = home_row[0]
    assert content_hash is not None
    assert store.has_body(content_hash)

    # Verify link graph has duplicate anchors
    links_rows = conn.execute(
        "SELECT destination_raw, anchor_text FROM links "
        "WHERE destination_raw = '/admissions'"
    ).fetchall()
    assert len(links_rows) == 2  # Both duplicate anchors preserved

    # Verify mailto/tel/javascript preserved in links table
    non_web = conn.execute(
        "SELECT destination_raw FROM links "
        "WHERE destination_raw LIKE 'mailto:%' "
        "OR destination_raw LIKE 'tel:%'"
    ).fetchall()
    assert len(non_web) == 2

    # Verify classifications and crawl states in urls table
    def get_url_state(norm_pattern: str) -> tuple[str, str]:
        row = conn.execute(
            "SELECT classification, crawl_state FROM urls WHERE normalized_url LIKE ?",
            (f"%{norm_pattern}%",),
        ).fetchone()
        return (row[0], row[1]) if row else ("", "")

    # Admissions is PAGE and PENDING (queued)
    cls_adm, state_adm = get_url_state("admissions")
    assert cls_adm == "page"
    assert state_adm in ("queued", "pending")

    # www alias canonicalizes to the allowed internal host and remains queueable.
    alias_row = conn.execute(
        "SELECT normalized_url, classification, crawl_state FROM urls "
        "WHERE normalized_url = 'https://bitmesra.ac.in/contact'"
    ).fetchone()
    assert alias_row is not None
    assert alias_row[1] == "page"
    assert alias_row[2] in ("queued", "pending")

    # PDF is DOCUMENT and EXCLUDED
    cls_pdf, state_pdf = get_url_state("brochure.pdf")
    assert cls_pdf == "document"
    assert state_pdf == "excluded"

    # Logo is ASSET and EXCLUDED
    cls_logo, state_logo = get_url_state("logo.png")
    assert cls_logo == "asset"
    assert state_logo == "excluded"

    # External is EXTERNAL_REFERENCE and EXCLUDED
    cls_ext, state_ext = get_url_state("example.com")
    assert cls_ext == "external_reference"
    assert state_ext == "excluded"

    # YouTube is EXTERNAL_SERVICE and EXCLUDED
    cls_yt, state_yt = get_url_state("youtube.com")
    assert cls_yt == "external_service"
    assert state_yt == "excluded"

    # Protected service is PROTECTED_SERVICE and EXCLUDED
    cls_prot, state_prot = get_url_state("/admin/login")
    assert cls_prot == "protected_service"
    assert state_prot == "excluded"

    # Template junk is LEGACY_TEMPLATE_JUNK_CANDIDATE and EXCLUDED
    cls_junk, state_junk = get_url_state("shop.html")
    assert cls_junk == "legacy_template_junk_candidate"
    assert state_junk == "excluded"

    conn.close()


# ======================================================================
# 5. HTTP Outcomes (Tests 44-52)
# ======================================================================


def test_http_3xx_redirect_handling(temp_crawler_env):
    """44-45. 3xx not auto-followed; Location registered as REDIRECT_DESTINATION."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            302,
            headers={"location": "/redirected-target"},
            text="Redirecting...",
        )

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-3xx",
        seeds=("https://bitmesra.ac.in/",),
        live=True,
        max_urls=1,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    orchestrator.run()

    conn = connect_database(db_path)
    # Source is REVIEW_REQUIRED
    src = conn.execute(
        "SELECT crawl_state, error_code FROM urls WHERE normalized_url = 'https://bitmesra.ac.in/'"
    ).fetchone()
    assert src[0] == "review_required"
    assert src[1] == "http_redirect"

    # Destination registered with REDIRECT_DESTINATION provenance
    dest = conn.execute(
        "SELECT id FROM urls WHERE normalized_url = 'https://bitmesra.ac.in/redirected-target'"
    ).fetchone()
    assert dest is not None
    disc = conn.execute(
        "SELECT source_type FROM discoveries WHERE url_id = ?", (dest[0],)
    ).fetchone()
    assert disc[0] == DiscoverySourceType.REDIRECT_DESTINATION
    conn.close()


def test_http_404_terminal(temp_crawler_env):
    """46. HTTP 404 marked FAILED_TERMINAL."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(404, text="Not Found")

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-404",
        seeds=("https://bitmesra.ac.in/missing",),
        live=True,
        max_urls=1,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    assert summary.failed_terminal_count == 1
    conn = connect_database(db_path)
    state = conn.execute(
        "SELECT crawl_state FROM urls WHERE normalized_url = 'https://bitmesra.ac.in/missing'"
    ).fetchone()[0]
    conn.close()
    assert state == "failed_terminal"


@pytest.mark.parametrize("status_code", [401, 403, 429])
def test_http_auth_and_rate_limit_stops_invocation(temp_crawler_env, status_code):
    """47-48. 401/403 and 429 mark review_required and stop invocation."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(status_code, text="Blocked")

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id=f"smoke-stop-{status_code}",
        seeds=(
            "https://bitmesra.ac.in/first",
            "https://bitmesra.ac.in/second",
        ),
        live=True,
        max_urls=5,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    # Stopped after first content request
    assert summary.content_fetch_attempts == 1
    assert summary.review_required_count >= 1


def test_http_5xx_retryable(temp_crawler_env):
    """49. HTTP 5xx marked FAILED_RETRYABLE."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(500, text="Internal Server Error")

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-500",
        seeds=("https://bitmesra.ac.in/server-error",),
        live=True,
        max_urls=1,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    assert summary.failed_retryable_count == 1


def test_unexpected_non_html_content_type(temp_crawler_env):
    """50. Unexpected non-HTML content type marked review_required."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"content-type": "application/json"},
            text='{"data": 123}',
        )

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-non-html",
        seeds=("https://bitmesra.ac.in/api-endpoint",),
        live=True,
        max_urls=1,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    assert summary.successful_snapshots == 0
    assert summary.review_required_count == 1


def test_transport_failure_retryable_and_no_accidental_fetched(
    temp_crawler_env,
):
    """51-52. Transport failure marked retryable; no accidental FETCHED mark."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        raise httpx.ConnectTimeout("Connection timed out")

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-timeout",
        seeds=("https://bitmesra.ac.in/timeout",),
        live=True,
        max_urls=1,
    )
    orchestrator = SmokeOrchestrator(config, fetcher=fetcher)
    summary = orchestrator.run()

    assert summary.failed_retryable_count == 1
    assert summary.fetched_count == 0


# ======================================================================
# 6. Persistence & Observation Repository (Tests 53-57)
# ======================================================================


def test_smoke_observation_repository_contract(temp_crawler_env):
    """53-56. Observation helper validates IDs and does not own crawl state."""
    db_path, _ = temp_crawler_env
    migrate(db_path)
    conn = connect_database(db_path)
    reg = RegistryRepository(conn)
    url = reg.register_url(
        "https://bitmesra.ac.in/test",
        "https://bitmesra.ac.in/test",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.QUEUED,
    )

    repo = SmokeObservationRepository(conn)

    # 53. Validates positive ID
    with pytest.raises(RegistryValidationError):
        repo.update_observation(-1, http_status=200)

    with pytest.raises(RegistryNotFoundError):
        repo.update_observation(99999, http_status=200)

    # Update observation
    updated = repo.update_observation(
        url.id,
        http_status=200,
        content_type="text/html; charset=utf-8",
        final_url="https://bitmesra.ac.in/test",
        content_hash="a" * 64,
        error_code="none",
        error_detail="all ok",
    )
    assert updated.http_status == 200
    assert updated.content_type == "text/html; charset=utf-8"
    assert updated.final_url == "https://bitmesra.ac.in/test"
    assert updated.content_hash == "a" * 64

    # 54. Scheduler alone owns crawl_state; observation repo preserved it
    assert updated.crawl_state == CrawlState.QUEUED

    # 55. Connection remains usable
    row = conn.execute("SELECT 1").fetchone()
    assert row[0] == 1
    conn.close()


def test_snapshot_dedup_safety(temp_crawler_env):
    """57. Same run_id snapshot dedup remains safe and idempotent."""
    _, storage_root = temp_crawler_env
    store = SnapshotStore(storage_root, run_id="smoke-dedup")

    fetch_result = FetchResult(
        requested_url="https://bitmesra.ac.in/page1",
        normalized_url="https://bitmesra.ac.in/page1",
        method="GET",
        status_code=200,
        response_url="https://bitmesra.ac.in/page1",
        headers=CaseInsensitiveMapping({"content-type": "text/html"}),
        body=b"<html><body>Same content</body></html>",
        attempt_count=1,
    )
    now = datetime.now(UTC)

    rec1 = store.store(fetch_result, fetched_at=now)
    rec2 = store.store(fetch_result, fetched_at=now)
    assert rec1.sha256 == rec2.sha256
    assert rec2.deduplicated_body is True


# ======================================================================
# 7. Reports Generation (Tests 58-59)
# ======================================================================


def test_reports_written_only_if_requested(temp_crawler_env, tmp_path):
    """58-59. Reports written only if requested; produces exact 7 CRAWL-015 files."""
    db_path, storage_root = temp_crawler_env
    reports_dir = tmp_path / "reports"

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>Report test</body></html>",
        )

    fetcher = make_mock_fetcher(handler)

    # A. Without reports-dir -> no reports written
    config_no_rep = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-no-reports",
        seeds=("https://bitmesra.ac.in/",),
        live=True,
        max_urls=1,
        reports_dir=None,
    )
    orch_no_rep = SmokeOrchestrator(config_no_rep, fetcher=fetcher)
    summary_no_rep = orch_no_rep.run()
    assert summary_no_rep.reports_written is None
    assert not reports_dir.exists()

    # B. With reports-dir -> writes exact seven CRAWL-015 reports
    config_rep = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-with-reports",
        seeds=("https://bitmesra.ac.in/",),
        live=True,
        max_urls=1,
        reports_dir=reports_dir,
    )
    orch_rep = SmokeOrchestrator(config_rep, fetcher=fetcher)
    summary_rep = orch_rep.run()
    assert summary_rep.reports_written == reports_dir
    assert reports_dir.is_dir()

    expected_files = {
        "summary.json",
        "statuses.csv",
        "route_families.csv",
        "failures.csv",
        "documents.csv",
        "external_hosts.csv",
        "template_junk_candidates.csv",
    }
    written_files = {p.name for p in reports_dir.iterdir() if p.is_file()}
    assert written_files == expected_files


# ======================================================================
# CRAWL-016A: retry deferral and interrupt recovery
# ======================================================================


def test_retryable_http_500_is_deferred_until_next_invocation(temp_crawler_env):
    """A 500 response is claimed once and left retryable for the next run."""
    db_path, storage_root = temp_crawler_env
    content_calls: list[str] = []

    def failing_handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        content_calls.append(str(request.url))
        return httpx.Response(500, text="server error")

    first = SmokeOrchestrator(
        SmokeConfig(
            db_path=db_path,
            storage_root=storage_root,
            run_id="retry-deferral",
            seeds=("https://bitmesra.ac.in/retry-me",),
            live=True,
            max_urls=5,
        ),
        fetcher=make_mock_fetcher(failing_handler),
    ).run()

    assert first.content_fetch_attempts == 1
    assert len(content_calls) == 1

    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/retry-me'"
        ).fetchone()
        assert row == ("failed_retryable", 1)
    finally:
        conn.close()

    def success_handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>recovered</body></html>",
        )

    second = SmokeOrchestrator(
        SmokeConfig(
            db_path=db_path,
            storage_root=storage_root,
            run_id="retry-deferral",
            seeds=("https://bitmesra.ac.in/retry-me",),
            live=True,
            max_urls=5,
        ),
        fetcher=make_mock_fetcher(success_handler),
    ).run()

    assert second.fetched_count == 1
    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/retry-me'"
        ).fetchone()
        assert row == ("fetched", 2)
    finally:
        conn.close()


def test_persistent_500_exhausts_retries_after_three_claims(temp_crawler_env):
    """15. Persistent 500 across 3 invocations exhausts to REVIEW_REQUIRED."""
    db_path, storage_root = temp_crawler_env
    content_calls: list[str] = []

    def failing_handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        content_calls.append(str(request.url))
        return httpx.Response(500, text="server error 500")

    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-exhaust-500",
        seeds=("https://bitmesra.ac.in/persistent-500",),
        live=True,
        max_urls=5,
    )

    # Invocation 1: first failure -> FAILED_RETRYABLE fetch_count 1
    first = SmokeOrchestrator(
        config,
        fetcher=make_mock_fetcher(failing_handler),
    ).run()
    assert first.content_fetch_attempts == 1
    assert len(content_calls) == 1
    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count, error_code FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/persistent-500'"
        ).fetchone()
        assert row == ("failed_retryable", 1, "http_server_error")
    finally:
        conn.close()

    # Invocation 2: second failure -> FAILED_RETRYABLE fetch_count 2
    second = SmokeOrchestrator(
        config,
        fetcher=make_mock_fetcher(failing_handler),
    ).run()
    assert second.content_fetch_attempts == 1
    assert len(content_calls) == 2
    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count, error_code FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/persistent-500'"
        ).fetchone()
        assert row == ("failed_retryable", 2, "http_server_error")
    finally:
        conn.close()

    # Invocation 3: third failure -> FAILED_RETRYABLE fetch_count 3
    third = SmokeOrchestrator(
        config,
        fetcher=make_mock_fetcher(failing_handler),
    ).run()
    assert third.content_fetch_attempts == 1
    assert len(content_calls) == 3
    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count, error_code FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/persistent-500'"
        ).fetchone()
        assert row == ("failed_retryable", 3, "http_server_error")
    finally:
        conn.close()

    # Invocation 4: startup moves row to REVIEW_REQUIRED before content claim;
    # content handler is NOT called; count remains 3; retry_exhausted
    fourth = SmokeOrchestrator(
        config,
        fetcher=make_mock_fetcher(failing_handler),
    ).run()
    assert fourth.content_fetch_attempts == 0
    assert len(content_calls) == 3  # not called in 4th invocation
    assert fourth.review_required_count == 1
    assert fourth.failed_retryable_count == 0

    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count, error_code, error_detail FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/persistent-500'"
        ).fetchone()
        assert row[0] == "review_required"
        assert row[1] == 3
        assert row[2] == "retry_exhausted"
        assert "budget=3" in row[3]
        assert "after 3 scheduler claims" in row[3]
    finally:
        conn.close()


def test_transport_failure_not_scheduler_retried_same_invocation(temp_crawler_env):
    """Transport retries stay inside SafeFetcher; scheduler claims the URL once."""
    db_path, storage_root = temp_crawler_env

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        raise httpx.ConnectTimeout("offline fixture timeout")

    summary = SmokeOrchestrator(
        SmokeConfig(
            db_path=db_path,
            storage_root=storage_root,
            run_id="transport-deferral",
            seeds=("https://bitmesra.ac.in/timeout-once",),
            live=True,
            max_urls=5,
        ),
        fetcher=make_mock_fetcher(handler),
    ).run()

    assert summary.content_fetch_attempts == 1
    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/timeout-once'"
        ).fetchone()
        assert row == ("failed_retryable", 1)
    finally:
        conn.close()


def test_new_pending_child_can_fetch_same_invocation(temp_crawler_env):
    """Newly discovered pending pages remain eligible in the current run."""
    db_path, storage_root = temp_crawler_env
    fetched: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        fetched.append(url)
        if url == "https://bitmesra.ac.in/":
            return httpx.Response(
                200,
                headers={"content-type": "text/html"},
                text='<html><body><a href="/child">Child</a></body></html>',
            )
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>child</body></html>",
        )

    summary = SmokeOrchestrator(
        SmokeConfig(
            db_path=db_path,
            storage_root=storage_root,
            run_id="pending-child",
            seeds=("https://bitmesra.ac.in/",),
            live=True,
            max_urls=2,
        ),
        fetcher=make_mock_fetcher(handler),
    ).run()

    assert fetched == [
        "https://bitmesra.ac.in/",
        "https://bitmesra.ac.in/child",
    ]
    assert summary.content_fetch_attempts == 2
    assert summary.fetched_count == 2


def test_failed_retryable_present_before_invocation_is_attempted_once(
    temp_crawler_env,
):
    """A pre-existing FAILED_RETRYABLE row is queued once at invocation start."""
    db_path, storage_root = temp_crawler_env
    migrate(db_path)
    conn = connect_database(db_path)
    reg = RegistryRepository(conn)
    reg.register_url(
        "https://bitmesra.ac.in/preexisting-retry",
        "https://bitmesra.ac.in/preexisting-retry",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.FAILED_RETRYABLE,
    )
    conn.close()

    attempt_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        attempt_urls.append(url)
        return httpx.Response(500, text="still failing")

    fetcher = make_mock_fetcher(handler)
    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="preexisting-retry-test",
        seeds=("https://bitmesra.ac.in/preexisting-retry",),
        live=True,
        max_urls=5,
    )
    summary = SmokeOrchestrator(config, fetcher=fetcher).run()

    # Pre-existing retryable URL was attempted exactly once in this run
    assert attempt_urls == ["https://bitmesra.ac.in/preexisting-retry"]
    assert summary.content_fetch_attempts == 1
    assert summary.failed_retryable_count == 1

    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/preexisting-retry'"
        ).fetchone()
        assert row == ("failed_retryable", 1)
    finally:
        conn.close()


def test_keyboard_interrupt_propagates_and_next_run_recovers(
    temp_crawler_env,
    capsys: pytest.CaptureFixture[str],
):
    """Interrupted FETCHING state is durable and recovered on the next run."""
    db_path, storage_root = temp_crawler_env

    def interrupting_handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        raise KeyboardInterrupt

    interrupted = SmokeOrchestrator(
        SmokeConfig(
            db_path=db_path,
            storage_root=storage_root,
            run_id="interrupt-recovery",
            seeds=("https://bitmesra.ac.in/interrupted-page",),
            live=True,
            max_urls=3,
        ),
        fetcher=make_mock_fetcher(interrupting_handler),
    )

    with pytest.raises(KeyboardInterrupt):
        interrupted.run()

    out = capsys.readouterr().out
    assert "Crawl interrupted. Current durable state will be recovered" in out

    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/interrupted-page'"
        ).fetchone()
        assert row == ("fetching", 1)
    finally:
        conn.close()

    def success_handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>resumed</body></html>",
        )

    resumed = SmokeOrchestrator(
        SmokeConfig(
            db_path=db_path,
            storage_root=storage_root,
            run_id="interrupt-recovery",
            seeds=("https://bitmesra.ac.in/interrupted-page",),
            live=True,
            max_urls=3,
        ),
        fetcher=make_mock_fetcher(success_handler),
    ).run()

    assert resumed.fetched_count == 1
    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/interrupted-page'"
        ).fetchone()
        assert row == ("fetched", 2)
    finally:
        conn.close()


def test_cli_main_returns_130_for_keyboard_interrupt(
    temp_crawler_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The CLI exposes a conventional nonzero interrupt exit code."""
    db_path, storage_root = temp_crawler_env

    def raise_interrupt(_self: SmokeOrchestrator):
        raise KeyboardInterrupt

    monkeypatch.setattr(SmokeOrchestrator, "run", raise_interrupt)

    code = main(
        [
            "smoke",
            "--live",
            "--db",
            str(db_path),
            "--storage-root",
            str(storage_root),
            "--run-id",
            "interrupt-cli",
            "--seed",
            "https://bitmesra.ac.in/",
        ]
    )

    assert code == 130


# ======================================================================
# CRAWL-017F: smoke startup recovery before robots bootstrap
# ======================================================================


def test_prior_fetching_row_recovered_before_robots_429_stop(temp_crawler_env):
    """Prior FETCHING row with fetch_count=1 is recovered before robots 429 stops.

    Row is recovered to FAILED_RETRYABLE and no content URL is requested.
    """
    db_path, storage_root = temp_crawler_env
    migrate(db_path)
    conn = connect_database(db_path)
    reg = RegistryRepository(conn)
    rec = reg.register_url(
        "https://bitmesra.ac.in/crashed-fetching-1",
        "https://bitmesra.ac.in/crashed-fetching-1",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.FETCHING,
    )
    conn.execute("UPDATE urls SET fetch_count = 1 WHERE id = ?", (rec.id,))
    conn.commit()
    conn.close()

    content_requested = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal content_requested
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(429, text="Too Many Requests")
        content_requested = True
        return httpx.Response(200, text="content")

    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-recovery-429-budget1",
        seeds=("https://bitmesra.ac.in/crashed-fetching-1",),
        live=True,
        max_urls=5,
    )
    summary = SmokeOrchestrator(config, fetcher=make_mock_fetcher(handler)).run()

    # Robots stop condition met; no content attempted
    assert "Robots stop condition" in summary.stop_reason
    assert summary.content_fetch_attempts == 0
    assert not content_requested

    # Row is recovered to FAILED_RETRYABLE and fetch_count remains 1
    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/crashed-fetching-1'"
        ).fetchone()
        assert row == ("failed_retryable", 1)
    finally:
        conn.close()


def test_prior_fetching_row_exhausted_before_robots_429_stop(temp_crawler_env):
    """Prior FETCHING row (count=3) is recovered and exhausted before robots 429.

    recover_interrupted sets FAILED_RETRYABLE, exhaust_retryable sets REVIEW_REQUIRED.
    """
    db_path, storage_root = temp_crawler_env
    migrate(db_path)
    conn = connect_database(db_path)
    reg = RegistryRepository(conn)
    rec = reg.register_url(
        "https://bitmesra.ac.in/crashed-fetching-3",
        "https://bitmesra.ac.in/crashed-fetching-3",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.FETCHING,
    )
    conn.execute(
        "UPDATE urls SET fetch_count = 3, error_code = 'prior_error', "
        "error_detail = 'prior_detail' WHERE id = ?",
        (rec.id,),
    )
    conn.commit()
    conn.close()

    content_requested = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal content_requested
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(429, text="Too Many Requests")
        content_requested = True
        return httpx.Response(200, text="content")

    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-recovery-429-exhaust",
        seeds=("https://bitmesra.ac.in/crashed-fetching-3",),
        live=True,
        max_urls=5,
    )
    summary = SmokeOrchestrator(config, fetcher=make_mock_fetcher(handler)).run()

    # Robots stop condition met; no content attempted
    assert "Robots stop condition" in summary.stop_reason
    assert summary.content_fetch_attempts == 0
    assert not content_requested

    # Row was recovered to FAILED_RETRYABLE, then exhausted to REVIEW_REQUIRED
    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count, error_code, error_detail FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/crashed-fetching-3'"
        ).fetchone()
        assert row[0] == "review_required"
        assert row[1] == 3
        assert row[2] == "retry_exhausted"
        assert "budget=3" in row[3]
    finally:
        conn.close()


def test_prior_fetching_row_exhausted_before_robots_500_stop(temp_crawler_env):
    """Prior FETCHING row (count=3) is recovered and exhausted before robots 5xx.

    Ensures at-budget row transitions to REVIEW_REQUIRED when robots returns 5xx.
    """
    db_path, storage_root = temp_crawler_env
    migrate(db_path)
    conn = connect_database(db_path)
    reg = RegistryRepository(conn)
    rec = reg.register_url(
        "https://bitmesra.ac.in/crashed-fetching-500",
        "https://bitmesra.ac.in/crashed-fetching-500",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.FETCHING,
    )
    conn.execute(
        "UPDATE urls SET fetch_count = 3, error_code = 'prior_500', "
        "error_detail = 'prior_500_detail' WHERE id = ?",
        (rec.id,),
    )
    conn.commit()
    conn.close()

    content_requested = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal content_requested
        if str(request.url) == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(500, text="Internal Server Error")
        content_requested = True
        return httpx.Response(200, text="content")

    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-recovery-500-exhaust",
        seeds=("https://bitmesra.ac.in/crashed-fetching-500",),
        live=True,
        max_urls=5,
    )
    summary = SmokeOrchestrator(config, fetcher=make_mock_fetcher(handler)).run()

    # Robots stop condition met; no content attempted
    assert "Robots stop condition" in summary.stop_reason
    assert summary.content_fetch_attempts == 0
    assert not content_requested

    # Row was recovered to FAILED_RETRYABLE, then exhausted to REVIEW_REQUIRED
    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count, error_code, error_detail FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/crashed-fetching-500'"
        ).fetchone()
        assert row[0] == "review_required"
        assert row[1] == 3
        assert row[2] == "retry_exhausted"
        assert "budget=3" in row[3]
    finally:
        conn.close()


def test_successful_robots_recovers_queues_and_processes_seeds_and_content(
    temp_crawler_env,
):
    """Successful robots path recovers interrupted rows and processes content."""
    db_path, storage_root = temp_crawler_env
    migrate(db_path)
    conn = connect_database(db_path)
    reg = RegistryRepository(conn)
    rec = reg.register_url(
        "https://bitmesra.ac.in/interrupted-prior",
        "https://bitmesra.ac.in/interrupted-prior",
        classification=UrlClassification.PAGE,
        crawl_state=CrawlState.FETCHING,
    )
    conn.execute("UPDATE urls SET fetch_count = 1 WHERE id = ?", (rec.id,))
    conn.commit()
    conn.close()

    requested_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://bitmesra.ac.in/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        requested_urls.append(url)
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>Hello recovered world</body></html>",
        )

    config = SmokeConfig(
        db_path=db_path,
        storage_root=storage_root,
        run_id="smoke-recovery-success",
        seeds=("https://bitmesra.ac.in/new-seed",),
        live=True,
        max_urls=5,
    )
    summary = SmokeOrchestrator(config, fetcher=make_mock_fetcher(handler)).run()

    # Both the recovered prior URL and the new seed are processed
    assert "https://bitmesra.ac.in/interrupted-prior" in requested_urls
    assert "https://bitmesra.ac.in/new-seed" in requested_urls
    assert summary.successful_snapshots == 2
    assert summary.content_fetch_attempts == 2

    conn = connect_database(db_path)
    try:
        row = conn.execute(
            "SELECT crawl_state, fetch_count FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/interrupted-prior'"
        ).fetchone()
        assert row == ("fetched", 2)

        row_seed = conn.execute(
            "SELECT crawl_state, fetch_count FROM urls "
            "WHERE normalized_url = 'https://bitmesra.ac.in/new-seed'"
        ).fetchone()
        assert row_seed == ("fetched", 1)
    finally:
        conn.close()

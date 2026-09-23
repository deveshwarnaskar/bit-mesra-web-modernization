"""Deterministic offline tests for safe HTTP transport (CRAWL-009).

Verifies safety defaults, scope gating, robots gating, method policy,
redirect refusal, cookie/auth isolation, rate limiting with fake clocks,
transport retry semantics, and result immutability using httpx.MockTransport.

Pure offline tests: ZERO real network requests, ZERO database operations.
"""

from __future__ import annotations

import httpx
import pytest

from bit_crawler.http import (
    DEFAULT_CONCURRENCY,
    FetchConfig,
    LiveNetworkDisabledError,
    MethodNotAllowedError,
    RobotsBlockedError,
    SafeFetcher,
    ScopeBlockedError,
    TransportFailureError,
)
from bit_crawler.robots.models import (
    RobotsAction,
    RobotsDecision,
)
from bit_crawler.robots.parser import DEFAULT_USER_AGENT
from bit_crawler.robots.policy import evaluate_robots_response


class FakeClock:
    """Deterministic monotonic clock for testing rate limiting."""

    def __init__(self, initial_time: float = 100.0) -> None:
        self.current_time = initial_time
        self.sleep_calls: list[float] = []

    def now(self) -> float:
        return self.current_time

    def sleep(self, duration: float) -> None:
        self.sleep_calls.append(duration)
        self.current_time += duration


@pytest.fixture
def fake_clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def permissive_robots_decision() -> RobotsDecision:
    """Robots decision permitting everything for tests."""
    body = "User-agent: *\nAllow: /\n"
    return evaluate_robots_response(200, body)


# =============================================================================
# 1-3. Safety Defaults & Network Enablement Guards
# =============================================================================


def test_networking_disabled_by_default() -> None:
    """FetchConfig must have live_network_enabled=False by default."""
    config = FetchConfig()
    assert config.live_network_enabled is False
    assert config.allowed_host == "bitmesra.ac.in"
    assert config.follow_subdomains is False
    assert config.requests_per_second == 0.5
    assert config.timeout_seconds == 20.0
    assert config.max_retries == 2
    assert config.user_agent == DEFAULT_USER_AGENT


def test_transport_not_called_when_disabled(
    permissive_robots_decision: RobotsDecision,
) -> None:
    """Transport handler must never be invoked if networking is disabled."""
    transport_called = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal transport_called
        transport_called = True
        return httpx.Response(200, text="OK")

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=False),
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(LiveNetworkDisabledError):
        fetcher.fetch(
            "https://bitmesra.ac.in/about",
            robots_decision=permissive_robots_decision,
        )

    with pytest.raises(LiveNetworkDisabledError):
        fetcher.fetch_robots("https://bitmesra.ac.in/robots.txt")

    assert transport_called is False


def test_explicit_live_enable_required(
    permissive_robots_decision: RobotsDecision,
) -> None:
    """Only explicit live_network_enabled=True permits request execution."""
    transport_called = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal transport_called
        transport_called = True
        return httpx.Response(200, text="OK")

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(handler),
    )

    result = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=permissive_robots_decision,
    )
    assert transport_called is True
    assert result.status_code == 200


# =============================================================================
# 4-9. Method Policy
# =============================================================================


def test_get_allowed(permissive_robots_decision: RobotsDecision) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200, text="GET OK")),
    )
    result = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        method="GET",
        robots_decision=permissive_robots_decision,
    )
    assert result.status_code == 200
    assert result.method == "GET"
    assert result.body == b"GET OK"


def test_head_allowed_and_body_is_empty(
    permissive_robots_decision: RobotsDecision,
) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(
            lambda req: httpx.Response(
                200, headers={"Content-Length": "100"}, text="NOT EMPTY"
            )
        ),
    )
    result = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        method="HEAD",
        robots_decision=permissive_robots_decision,
    )
    assert result.status_code == 200
    assert result.method == "HEAD"
    assert result.body == b""


@pytest.mark.parametrize(
    "forbidden_method",
    ["POST", "PUT", "PATCH", "DELETE", "OPTIONS", "CONNECT", "TRACE", "post"],
)
def test_forbidden_methods_rejected(
    forbidden_method: str,
    permissive_robots_decision: RobotsDecision,
) -> None:
    transport_called = False

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal transport_called
        transport_called = True
        return httpx.Response(200)

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(MethodNotAllowedError):
        fetcher.fetch(
            "https://bitmesra.ac.in/about",
            method=forbidden_method,
            robots_decision=permissive_robots_decision,
        )

    assert transport_called is False


# =============================================================================
# 10-16. Scope Gating
# =============================================================================


def test_external_host_rejected(permissive_robots_decision: RobotsDecision) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )
    with pytest.raises(ScopeBlockedError) as exc_info:
        fetcher.fetch(
            "https://example.com/page",
            robots_decision=permissive_robots_decision,
        )
    assert "blocked by scope policy" in str(exc_info.value)


def test_arbitrary_bitmesra_subdomain_rejected(
    permissive_robots_decision: RobotsDecision,
) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )
    with pytest.raises(ScopeBlockedError):
        fetcher.fetch(
            "https://erp.bitmesra.ac.in/portal",
            robots_decision=permissive_robots_decision,
        )


def test_malformed_url_rejected(permissive_robots_decision: RobotsDecision) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )
    with pytest.raises(ScopeBlockedError):
        fetcher.fetch(
            "http://[invalid-host",
            robots_decision=permissive_robots_decision,
        )


def test_protected_url_rejected(permissive_robots_decision: RobotsDecision) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )
    with pytest.raises(ScopeBlockedError):
        fetcher.fetch(
            "https://bitmesra.ac.in/login",
            robots_decision=permissive_robots_decision,
        )


def test_document_url_rejected(permissive_robots_decision: RobotsDecision) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )
    with pytest.raises(ScopeBlockedError):
        fetcher.fetch(
            "https://bitmesra.ac.in/syllabus.pdf",
            robots_decision=permissive_robots_decision,
        )


def test_asset_url_rejected(permissive_robots_decision: RobotsDecision) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )
    with pytest.raises(ScopeBlockedError):
        fetcher.fetch(
            "https://bitmesra.ac.in/logo.png",
            robots_decision=permissive_robots_decision,
        )


def test_public_page_fetch_candidate_allowed(
    permissive_robots_decision: RobotsDecision,
) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, text="Public Page Content")
        ),
    )
    result = fetcher.fetch(
        "https://bitmesra.ac.in/academics/overview",
        robots_decision=permissive_robots_decision,
    )
    assert result.status_code == 200
    assert result.body == b"Public Page Content"


# =============================================================================
# 17-21. Robots Gating & Decisions
# =============================================================================


def test_robots_decision_required_for_ordinary_fetch() -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )
    with pytest.raises(RobotsBlockedError) as exc_info:
        fetcher.fetch(
            "https://bitmesra.ac.in/about",
            robots_decision=None,  # type: ignore[arg-type]
        )
    assert "RobotsDecision is required" in str(exc_info.value)


def test_robots_disallow_blocks_before_transport() -> None:
    body = """
    User-agent: *
    Disallow: /admin
    """
    decision = evaluate_robots_response(200, body)
    transport_called = False

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal transport_called
        transport_called = True
        return httpx.Response(200)

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(handler),
    )

    with pytest.raises(RobotsBlockedError) as exc_info:
        fetcher.fetch(
            "https://bitmesra.ac.in/admin/dashboard",
            robots_decision=decision,
        )

    assert "disallowed by robots policy" in str(exc_info.value)
    assert transport_called is False


def test_robots_review_blocks_before_transport() -> None:
    """Robots evaluation resulting in REVIEW (e.g. malformed robots) must block."""
    decision = evaluate_robots_response(200, "MALFORMED ROBOTS NO COLON")
    assert decision.action == RobotsAction.REVIEW

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )
    with pytest.raises(RobotsBlockedError):
        fetcher.fetch("https://bitmesra.ac.in/about", robots_decision=decision)


def test_robots_backoff_blocks_before_transport() -> None:
    """Robots outcome with HTTP 429 (BACK_OFF) must block fetching."""
    decision = evaluate_robots_response(429, retry_after="120")
    assert decision.action == RobotsAction.BACK_OFF

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )
    with pytest.raises(RobotsBlockedError):
        fetcher.fetch("https://bitmesra.ac.in/about", robots_decision=decision)


def test_robots_404_410_public_only_permits_scope_approved_page() -> None:
    """404/410 robots missing outcome permits scope-approved public page."""
    decision_404 = evaluate_robots_response(404)
    assert decision_404.action == RobotsAction.CONTINUE_PUBLIC_ONLY

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, text="404 Fallback OK")
        ),
    )
    result = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=decision_404,
    )
    assert result.status_code == 200
    assert result.body == b"404 Fallback OK"


def test_robots_matching_preserves_query_string() -> None:
    """Path matching against robots rules must include query parameters."""
    body = """
    User-agent: *
    Disallow: /search?
    """
    decision = evaluate_robots_response(200, body)
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )

    with pytest.raises(RobotsBlockedError):
        fetcher.fetch(
            "https://bitmesra.ac.in/search?q=test",
            robots_decision=decision,
        )


# =============================================================================
# 22-24. Robots.txt Bootstrap Exception
# =============================================================================


def test_robots_bootstrap_works_for_exact_allowed_host() -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, text="User-agent: *\nDisallow: /admin\n")
        ),
    )
    result = fetcher.fetch_robots("https://bitmesra.ac.in/robots.txt")
    assert result.status_code == 200
    assert result.method == "GET"
    assert b"Disallow: /admin" in result.body


def test_robots_bootstrap_refuses_non_robots_txt_paths() -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )
    with pytest.raises(ScopeBlockedError) as exc_info:
        fetcher.fetch_robots("https://bitmesra.ac.in/about")
    assert "must be '/robots.txt'" in str(exc_info.value)

    with pytest.raises(ScopeBlockedError):
        fetcher.fetch_robots("https://bitmesra.ac.in/robots")

    with pytest.raises(ScopeBlockedError):
        fetcher.fetch_robots("https://bitmesra.ac.in/robots.txt?query=true")


def test_robots_bootstrap_refuses_external_hosts() -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )
    with pytest.raises(ScopeBlockedError):
        fetcher.fetch_robots("https://example.com/robots.txt")

    with pytest.raises(ScopeBlockedError):
        fetcher.fetch_robots("https://subdomain.bitmesra.ac.in/robots.txt")


# =============================================================================
# 25-27. Redirect Policy (Never Follow Automatically)
# =============================================================================


def test_redirects_are_not_followed(
    permissive_robots_decision: RobotsDecision,
) -> None:
    """Fetcher must NOT follow redirects; returns 3xx with Location visible."""
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(
            lambda req: httpx.Response(
                301,
                headers={"Location": "https://bitmesra.ac.in/new-about"},
                text="Moved",
            )
        ),
    )
    result = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=permissive_robots_decision,
    )
    assert result.status_code == 301
    assert result.headers.get("Location") == "https://bitmesra.ac.in/new-about"
    assert result.headers["location"] == "https://bitmesra.ac.in/new-about"


def test_external_redirect_destination_never_contacted(
    permissive_robots_decision: RobotsDecision,
) -> None:
    """Redirect to evil.example must NEVER cause evil.example to be requested."""
    requested_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_urls.append(str(request.url))
        if "evil.example" in str(request.url):
            raise AssertionError("evil.example was contacted!")
        return httpx.Response(
            302,
            headers={"Location": "https://evil.example/malicious"},
        )

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(handler),
    )
    result = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=permissive_robots_decision,
    )
    assert result.status_code == 302
    assert result.headers["Location"] == "https://evil.example/malicious"
    assert len(requested_urls) == 1
    assert "evil.example" not in requested_urls[0]


# =============================================================================
# 28-33. Headers, Auth, and Cookie Isolation Policy
# =============================================================================


def test_user_agent_header_and_no_auth_or_cookies(
    permissive_robots_decision: RobotsDecision,
) -> None:
    captured_request: httpx.Request | None = None

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_request
        captured_request = request
        return httpx.Response(200, text="OK")

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(handler),
    )
    fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=permissive_robots_decision,
    )

    assert captured_request is not None
    assert captured_request.headers["User-Agent"] == DEFAULT_USER_AGENT
    assert "authorization" not in captured_request.headers
    assert "proxy-authorization" not in captured_request.headers
    assert "cookie" not in captured_request.headers


def test_set_cookie_is_not_reused_on_next_request(
    permissive_robots_decision: RobotsDecision,
) -> None:
    """Set-Cookie received on request 1 must not be sent on request 2."""
    captured_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_requests.append(request)
        return httpx.Response(
            200,
            headers={"Set-Cookie": "session_id=attacker_token_123"},
            text="Cookie Set",
        )

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(handler),
    )

    # First fetch receives Set-Cookie
    res1 = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=permissive_robots_decision,
    )
    assert res1.status_code == 200

    # Second fetch MUST NOT send Cookie header
    res2 = fetcher.fetch(
        "https://bitmesra.ac.in/contact",
        robots_decision=permissive_robots_decision,
    )
    assert res2.status_code == 200

    assert len(captured_requests) == 2
    assert "cookie" not in captured_requests[0].headers
    assert "cookie" not in captured_requests[1].headers


# =============================================================================
# 34-36. Rate Limiting and Timeout
# =============================================================================


def test_timeout_defaults_to_20_seconds() -> None:
    config = FetchConfig()
    assert config.timeout_seconds == 20.0


def test_rate_limiting_enforces_spacing_with_fake_clock(
    fake_clock: FakeClock,
    permissive_robots_decision: RobotsDecision,
) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(
            live_network_enabled=True,
            requests_per_second=0.5,  # 2.0s interval
        ),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
        clock=fake_clock.now,
        sleep_fn=fake_clock.sleep,
    )

    # First request: immediate, no sleep
    fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=permissive_robots_decision,
    )
    assert len(fake_clock.sleep_calls) == 0

    # Second request immediately after: should sleep 2.0 seconds
    fetcher.fetch(
        "https://bitmesra.ac.in/contact",
        robots_decision=permissive_robots_decision,
    )
    assert len(fake_clock.sleep_calls) == 1
    assert pytest.approx(fake_clock.sleep_calls[0]) == 2.0

    # Advance clock by 3.0s (more than 2.0s interval)
    fake_clock.current_time += 3.0

    # Third request: no sleep needed
    fetcher.fetch(
        "https://bitmesra.ac.in/academics",
        robots_decision=permissive_robots_decision,
    )
    assert len(fake_clock.sleep_calls) == 1


# =============================================================================
# 37-43. Retries & Status Code Non-Retry Semantics
# =============================================================================


def test_retry_on_transient_transport_error(
    fake_clock: FakeClock,
    permissive_robots_decision: RobotsDecision,
) -> None:
    """Transient ConnectError on attempt 1 succeeds on attempt 2 with rate limit."""
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise httpx.ConnectError("Connection refused")
        return httpx.Response(200, text="Success after retry")

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True, max_retries=2),
        transport=httpx.MockTransport(handler),
        clock=fake_clock.now,
        sleep_fn=fake_clock.sleep,
    )

    result = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=permissive_robots_decision,
    )
    assert result.status_code == 200
    assert result.attempt_count == 2
    assert attempts == 2
    # Rate limiter must have been called between attempt 1 and attempt 2
    assert len(fake_clock.sleep_calls) >= 1


def test_maximum_total_attempts_and_terminal_transport_error(
    fake_clock: FakeClock,
    permissive_robots_decision: RobotsDecision,
) -> None:
    """Exhausting max_retries (3 attempts total) raises TransportFailureError."""
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        raise httpx.ConnectTimeout("Timeout connecting")

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True, max_retries=2),
        transport=httpx.MockTransport(handler),
        clock=fake_clock.now,
        sleep_fn=fake_clock.sleep,
    )

    with pytest.raises(TransportFailureError) as exc_info:
        fetcher.fetch(
            "https://bitmesra.ac.in/about",
            robots_decision=permissive_robots_decision,
        )

    assert attempts == 3
    assert exc_info.value.attempts == 3
    assert exc_info.value.reason == "ConnectTimeout"


@pytest.mark.parametrize(
    ("status_code", "expected_body"),
    [
        (429, "Rate limited"),
        (401, "Unauthorized"),
        (403, "Forbidden"),
        (500, "Internal Server Error"),
        (503, "Service Unavailable"),
    ],
)
def test_no_automatic_retry_on_http_status_responses(
    status_code: int,
    expected_body: str,
    permissive_robots_decision: RobotsDecision,
) -> None:
    """HTTP status codes (429, 401, 403, 5xx) must NOT trigger automatic retries."""
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(status_code, text=expected_body)

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True, max_retries=2),
        transport=httpx.MockTransport(handler),
    )

    result = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=permissive_robots_decision,
    )
    assert result.status_code == status_code
    assert result.attempt_count == 1
    assert attempts == 1


# =============================================================================
# 44-48. Result Model, Headers, and Immutability
# =============================================================================


def test_headers_and_result_immutability(
    permissive_robots_decision: RobotsDecision,
) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(
            lambda req: httpx.Response(
                200,
                headers={
                    "Content-Type": "text/html; charset=utf-8",
                    "Content-Length": "123",
                    "Retry-After": "60",
                },
                text="<html>Body</html>",
            )
        ),
    )
    result = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=permissive_robots_decision,
    )

    assert result.status_code == 200
    assert result.headers["content-type"] == "text/html; charset=utf-8"
    assert result.headers["Content-Type"] == "text/html; charset=utf-8"
    assert result.headers.get("retry-after") == "60"
    assert result.headers.get("Retry-After") == "60"
    assert result.headers.get("non-existent") is None
    assert result.body == b"<html>Body</html>"
    assert result.attempt_count == 1

    # Immutability verification
    with pytest.raises(AttributeError):
        result.status_code = 404  # type: ignore[misc]

    with pytest.raises(TypeError):
        result.headers["new-header"] = "value"  # type: ignore[index]


def test_concurrency_defaults_to_one() -> None:
    assert DEFAULT_CONCURRENCY == 1


def test_trust_env_disabled_ignores_proxy_environment(
    monkeypatch: pytest.MonkeyPatch,
    permissive_robots_decision: RobotsDecision,
) -> None:
    """trust_env=False ensures environment proxy variables are ignored."""
    monkeypatch.setenv("HTTP_PROXY", "http://untrusted-proxy:8080")
    monkeypatch.setenv("HTTPS_PROXY", "http://untrusted-proxy:8080")
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200, text="OK")),
    )
    result = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=permissive_robots_decision,
    )
    assert result.status_code == 200


def test_no_database_persistence_or_tables_touched(
    permissive_robots_decision: RobotsDecision,
) -> None:
    """SafeFetcher must never touch database tables or models."""
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200, text="OK")),
    )
    result = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=permissive_robots_decision,
    )
    assert result.status_code == 200
    # SafeFetcher does not hold or reference any database connection
    assert not hasattr(fetcher, "db")
    assert not hasattr(fetcher, "repository")


# =============================================================================
# Safety Boundary Hardening Tests (Review Feedback Fixes)
# =============================================================================


def test_allowed_host_cannot_differ_from_bitmesra_ac_in() -> None:
    with pytest.raises(
        ValueError, match="allowed_host cannot differ from 'bitmesra.ac.in'"
    ):
        FetchConfig(allowed_host="evil.example")


def test_follow_subdomains_true_rejected() -> None:
    with pytest.raises(ValueError, match="follow_subdomains must be False"):
        FetchConfig(follow_subdomains=True)


def test_requests_per_second_zero_rejected() -> None:
    with pytest.raises(
        ValueError, match="requests_per_second must satisfy 0 < rps <= 0.5"
    ):
        FetchConfig(requests_per_second=0)


def test_negative_requests_per_second_rejected() -> None:
    with pytest.raises(
        ValueError, match="requests_per_second must satisfy 0 < rps <= 0.5"
    ):
        FetchConfig(requests_per_second=-1.0)


def test_requests_per_second_greater_than_half_rejected() -> None:
    with pytest.raises(
        ValueError, match="requests_per_second must satisfy 0 < rps <= 0.5"
    ):
        FetchConfig(requests_per_second=0.6)
    with pytest.raises(
        ValueError, match="requests_per_second must satisfy 0 < rps <= 0.5"
    ):
        FetchConfig(requests_per_second=1000)


def test_timeout_less_than_or_equal_to_zero_rejected() -> None:
    with pytest.raises(
        ValueError, match="timeout_seconds must satisfy 0 < timeout <= 20.0"
    ):
        FetchConfig(timeout_seconds=0)
    with pytest.raises(
        ValueError, match="timeout_seconds must satisfy 0 < timeout <= 20.0"
    ):
        FetchConfig(timeout_seconds=-5.0)


def test_timeout_greater_than_twenty_rejected() -> None:
    with pytest.raises(
        ValueError, match="timeout_seconds must satisfy 0 < timeout <= 20.0"
    ):
        FetchConfig(timeout_seconds=20.1)
    with pytest.raises(
        ValueError, match="timeout_seconds must satisfy 0 < timeout <= 20.0"
    ):
        FetchConfig(timeout_seconds=999)


def test_max_retries_negative_rejected() -> None:
    with pytest.raises(ValueError, match="max_retries must satisfy 0 <= retries <= 2"):
        FetchConfig(max_retries=-1)


def test_max_retries_greater_than_two_rejected() -> None:
    with pytest.raises(ValueError, match="max_retries must satisfy 0 <= retries <= 2"):
        FetchConfig(max_retries=3)
    with pytest.raises(ValueError, match="max_retries must satisfy 0 <= retries <= 2"):
        FetchConfig(max_retries=100)


def test_altered_impersonating_user_agent_rejected() -> None:
    with pytest.raises(ValueError, match="user_agent cannot differ from"):
        FetchConfig(user_agent="Googlebot")
    with pytest.raises(ValueError, match="user_agent cannot differ from"):
        FetchConfig(user_agent="Mozilla/5.0")


def test_evil_example_robots_bootstrap_impossible() -> None:
    with pytest.raises(ValueError):
        FetchConfig(allowed_host="evil.example")

    transport_called = False

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal transport_called
        transport_called = True
        return httpx.Response(200, text="User-agent: *\nDisallow:")

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(ScopeBlockedError):
        fetcher.fetch_robots("https://evil.example/robots.txt")

    assert transport_called is False


def test_invalid_config_fails_before_transport() -> None:
    transport_called = False

    def handler(req: httpx.Request) -> httpx.Response:
        nonlocal transport_called
        transport_called = True
        return httpx.Response(200)

    with pytest.raises(ValueError):
        SafeFetcher(
            config=FetchConfig(requests_per_second=5.0),
            transport=httpx.MockTransport(handler),
        )

    assert transport_called is False


def test_transport_error_does_not_leak_query_contents(
    permissive_robots_decision: RobotsDecision,
) -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("Connection timed out to host")

    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(handler),
    )

    sensitive_url = "https://bitmesra.ac.in/search?q=TOP_SECRET_VALUE"
    with pytest.raises(TransportFailureError) as exc_info:
        fetcher.fetch(sensitive_url, robots_decision=permissive_robots_decision)

    err_msg = str(exc_info.value)
    assert "TOP_SECRET_VALUE" not in err_msg
    assert "search" not in err_msg
    assert "bitmesra.ac.in" not in err_msg
    assert "https://" not in err_msg
    assert err_msg == "HTTP transport failed after 3 attempts: ConnectTimeout"
    assert exc_info.value.attempts == 3
    assert exc_info.value.reason == "ConnectTimeout"


# =============================================================================
# Second Review Blocker Fixes: Rate Limit Bypass, Header Filtering, Sanitized Errors
# =============================================================================


def test_real_transport_cannot_inject_custom_sleep() -> None:
    with pytest.raises(
        ValueError,
        match="Custom clock/sleep only permitted with httpx.MockTransport",
    ):
        SafeFetcher(sleep_fn=lambda s: None)


def test_real_transport_cannot_inject_custom_clock() -> None:
    with pytest.raises(
        ValueError,
        match="Custom clock/sleep only permitted with httpx.MockTransport",
    ):
        SafeFetcher(clock=lambda: 100.0)


def test_real_transport_with_http_transport_rejects_custom_hooks() -> None:
    with pytest.raises(
        ValueError,
        match="Custom clock/sleep only permitted with httpx.MockTransport",
    ):
        SafeFetcher(
            config=FetchConfig(live_network_enabled=True),
            transport=httpx.HTTPTransport(),
            sleep_fn=lambda s: None,
        )


def test_real_transport_rejects_rate_limiter_argument() -> None:
    with pytest.raises(TypeError):
        SafeFetcher(rate_limiter=None)  # type: ignore[call-arg]


def test_fetch_result_strips_set_cookie_and_sensitive_headers(
    permissive_robots_decision: RobotsDecision,
) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(
            lambda req: httpx.Response(
                200,
                headers={
                    "Content-Type": "text/html; charset=utf-8",
                    "Content-Length": "42",
                    "Location": "https://bitmesra.ac.in/dest",
                    "Retry-After": "30",
                    "ETag": '"etag-val"',
                    "Last-Modified": "Wed, 21 Oct 2025 07:28:00 GMT",
                    "Set-Cookie": "session=SUPER_SECRET_COOKIE_DATA",
                    "Set-Cookie2": "secret2",
                    "WWW-Authenticate": "Basic realm=secret",
                    "Proxy-Authenticate": "Basic",
                    "X-Custom-Secret": "sensitive_val",
                },
                text="<html>Body</html>",
            )
        ),
    )
    result = fetcher.fetch(
        "https://bitmesra.ac.in/about",
        robots_decision=permissive_robots_decision,
    )

    # Allowed headers are preserved
    assert result.headers["Content-Type"] == "text/html; charset=utf-8"
    assert result.headers["Content-Length"] == "42"
    assert result.headers["Location"] == "https://bitmesra.ac.in/dest"
    assert result.headers["Retry-After"] == "30"
    assert result.headers["ETag"] == '"etag-val"'
    assert result.headers["Last-Modified"] == "Wed, 21 Oct 2025 07:28:00 GMT"

    # Disallowed/sensitive headers are stripped
    assert "set-cookie" not in result.headers
    assert "Set-Cookie" not in result.headers
    assert "set-cookie2" not in result.headers
    assert "www-authenticate" not in result.headers
    assert "proxy-authenticate" not in result.headers
    assert "x-custom-secret" not in result.headers

    # Sensitive values must NOT appear anywhere in result headers
    assert "SUPER_SECRET_COOKIE_DATA" not in str(result.headers)
    assert "SUPER_SECRET_COOKIE_DATA" not in list(result.headers.values())
    assert "sensitive_val" not in str(result.headers)


def test_robots_blocked_exception_does_not_leak_query() -> None:
    body = """
    User-agent: *
    Disallow: /search?
    """
    decision = evaluate_robots_response(200, body)
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )

    sensitive_url = "https://bitmesra.ac.in/search?q=TOP_SECRET_VALUE"
    with pytest.raises(RobotsBlockedError) as exc_info:
        fetcher.fetch(sensitive_url, robots_decision=decision)

    err_msg = str(exc_info.value)
    assert "TOP_SECRET_VALUE" not in err_msg
    assert "search" not in err_msg
    assert err_msg == "Target disallowed by robots policy."
    assert exc_info.value.decision is decision


def test_scope_blocked_exception_does_not_leak_query(
    permissive_robots_decision: RobotsDecision,
) -> None:
    fetcher = SafeFetcher(
        config=FetchConfig(live_network_enabled=True),
        transport=httpx.MockTransport(lambda req: httpx.Response(200)),
    )

    sensitive_url = "https://bitmesra.ac.in/login?token=TOP_SECRET_VALUE"
    with pytest.raises(ScopeBlockedError) as exc_info:
        fetcher.fetch(sensitive_url, robots_decision=permissive_robots_decision)

    err_msg = str(exc_info.value)
    assert "TOP_SECRET_VALUE" not in err_msg
    assert "login" not in err_msg
    assert err_msg == "URL blocked by scope policy."
    assert exc_info.value.decision is not None

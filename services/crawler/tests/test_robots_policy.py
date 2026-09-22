"""Deterministic tests for robots.txt decision policy and parser (CRAWL-008).

Verifies master-spec HTTP status transitions, robots parsing semantics,
longest-match rule precedence, exact vs wildcard agent precedence, and the
core safety invariant that robots failures and parse syntax errors never grant
unrestricted access. Pure offline tests with zero networking and zero database.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from bit_crawler.robots import (
    DEFAULT_USER_AGENT,
    AgentGroup,
    ParsedRobots,
    PathRule,
    RobotsAction,
    RobotsAvailability,
    RobotsDecision,
    evaluate_robots_failure,
    evaluate_robots_response,
    is_path_allowed,
    parse_robots_txt,
)

# =============================================================================
# 1. HTTP 200 Tests
# =============================================================================


def test_http_200_parse_and_obey() -> None:
    body = "User-agent: *\nDisallow: /admin"
    decision = evaluate_robots_response(200, body)
    assert decision.action == RobotsAction.PARSE_AND_OBEY
    assert decision.availability == RobotsAvailability.AVAILABLE
    assert decision.status_code == 200
    assert "http_200" in decision.reasons
    assert "robots_available" in decision.reasons
    assert decision.parsed_robots is not None
    assert decision.retry_after is None
    assert is_path_allowed(decision, "/public") is True
    assert is_path_allowed(decision, "/admin") is False


def test_http_200_empty_body() -> None:
    decision = evaluate_robots_response(200, "")
    assert decision.action == RobotsAction.PARSE_AND_OBEY
    assert decision.availability == RobotsAvailability.AVAILABLE
    assert decision.parsed_robots is not None
    assert len(decision.parsed_robots.groups) == 0
    # Empty robots allows everything
    assert is_path_allowed(decision, "/anything") is True


def test_http_200_bytes_body() -> None:
    decision = evaluate_robots_response(200, b"User-agent: *\nDisallow: /secret")
    assert decision.action == RobotsAction.PARSE_AND_OBEY
    assert decision.parsed_robots is not None
    assert is_path_allowed(decision, "/secret") is False
    assert is_path_allowed(decision, "/open") is True


# =============================================================================
# 2. HTTP 404 / 410 Missing Robots Tests
# =============================================================================


def test_http_404_missing_robots_continue_public_only() -> None:
    decision = evaluate_robots_response(404)
    assert decision.action == RobotsAction.CONTINUE_PUBLIC_ONLY
    assert decision.availability == RobotsAvailability.MISSING
    assert decision.status_code == 404
    assert decision.reasons == ("robots_missing", "http_404")
    assert decision.parsed_robots is None
    # Robots.txt does not disallow, but caller must follow public-only policy
    assert is_path_allowed(decision, "/any-page") is True


def test_http_410_missing_robots_continue_public_only() -> None:
    decision = evaluate_robots_response(410)
    assert decision.action == RobotsAction.CONTINUE_PUBLIC_ONLY
    assert decision.availability == RobotsAvailability.MISSING
    assert decision.status_code == 410
    assert decision.reasons == ("robots_missing", "http_410")
    assert decision.parsed_robots is None
    assert is_path_allowed(decision, "/any-page") is True


# =============================================================================
# 3. HTTP 401 / 403 Access Denied Tests
# =============================================================================


@pytest.mark.parametrize("status_code", [401, 403])
def test_http_access_denied_stops_host(status_code: int) -> None:
    decision = evaluate_robots_response(status_code)
    assert decision.action == RobotsAction.STOP_HOST_REVIEW
    assert decision.availability == RobotsAvailability.ACCESS_DENIED
    assert decision.status_code == status_code
    assert decision.reasons == ("access_denied", f"http_{status_code}")
    assert decision.parsed_robots is None
    # Access must NOT be granted
    assert is_path_allowed(decision, "/any-page") is False


# =============================================================================
# 4. HTTP 429 Rate Limited Tests
# =============================================================================


def test_http_429_back_off_without_retry_after() -> None:
    decision = evaluate_robots_response(429)
    assert decision.action == RobotsAction.BACK_OFF
    assert decision.availability == RobotsAvailability.RATE_LIMITED
    assert decision.status_code == 429
    assert decision.reasons == ("rate_limited", "http_429")
    assert decision.retry_after is None
    assert is_path_allowed(decision, "/any-page") is False


def test_http_429_back_off_preserves_retry_after() -> None:
    decision = evaluate_robots_response(429, retry_after="120")
    assert decision.action == RobotsAction.BACK_OFF
    assert decision.availability == RobotsAvailability.RATE_LIMITED
    assert decision.status_code == 429
    assert decision.retry_after == "120"
    assert is_path_allowed(decision, "/any-page") is False


# =============================================================================
# 5. HTTP 5xx Server Error Tests
# =============================================================================


@pytest.mark.parametrize("status_code", [500, 502, 503, 599])
def test_http_5xx_stops_host(status_code: int) -> None:
    decision = evaluate_robots_response(status_code)
    assert decision.action == RobotsAction.STOP_HOST_REVIEW
    assert decision.availability == RobotsAvailability.SERVER_ERROR
    assert decision.status_code == status_code
    assert decision.reasons == ("server_error", f"http_{status_code}")
    assert decision.parsed_robots is None
    # Access must NOT be granted
    assert is_path_allowed(decision, "/any-page") is False


# =============================================================================
# 6. Network Failure & Unexpected Status Tests
# =============================================================================


def test_terminal_network_failure() -> None:
    decision = evaluate_robots_failure("connect_timeout_after_3_retries")
    assert decision.action == RobotsAction.REVIEW
    assert decision.availability == RobotsAvailability.NETWORK_FAILURE
    assert decision.status_code is None
    assert decision.reasons == ("connect_timeout_after_3_retries",)
    assert decision.parsed_robots is None
    assert is_path_allowed(decision, "/any-page") is False


@pytest.mark.parametrize("status_code", [301, 302, 307, 308, 400, 418])
def test_unexpected_http_status_triggers_review(status_code: int) -> None:
    decision = evaluate_robots_response(status_code)
    assert decision.action == RobotsAction.REVIEW
    assert decision.availability == RobotsAvailability.UNEXPECTED_STATUS
    assert decision.status_code == status_code
    assert decision.reasons == ("unexpected_status_code", f"http_{status_code}")
    assert is_path_allowed(decision, "/any-page") is False


# =============================================================================
# 7. Core Safety Invariant: Failure & Malformed != Permission
# =============================================================================


@pytest.mark.parametrize(
    "decision",
    [
        evaluate_robots_response(500),
        evaluate_robots_response(503),
        evaluate_robots_response(401),
        evaluate_robots_response(403),
        evaluate_robots_response(429),
        evaluate_robots_response(301),
        evaluate_robots_response(200, "User-agent: *\nTHIS HAS NO COLON"),
        evaluate_robots_response(200, "THIS FILE HAS NO VALID ROBOTS DIRECTIVES"),
        evaluate_robots_failure(),
        None,
    ],
)
def test_robots_failure_never_grants_permission(
    decision: RobotsDecision | None,
) -> None:
    """Explicitly verify that failed robots evaluations NEVER grant crawling access."""
    assert is_path_allowed(decision, "/") is False
    assert is_path_allowed(decision, "/index.html") is False
    assert is_path_allowed(decision, "/about") is False


# =============================================================================
# 8. User-Agent Matching & Group Precedence Tests
# =============================================================================


def test_wildcard_user_agent() -> None:
    body = "User-agent: *\nDisallow: /blocked"
    parsed = parse_robots_txt(body)
    assert is_path_allowed(parsed, "/blocked", user_agent="custom-crawler") is False
    assert is_path_allowed(parsed, "/allowed", user_agent="custom-crawler") is True


def test_exact_crawler_user_agent() -> None:
    body = f"User-agent: {DEFAULT_USER_AGENT}\nDisallow: /crawler-blocked"
    parsed = parse_robots_txt(body)
    assert (
        is_path_allowed(parsed, "/crawler-blocked", user_agent=DEFAULT_USER_AGENT)
        is False
    )
    assert is_path_allowed(parsed, "/open", user_agent=DEFAULT_USER_AGENT) is True


def test_exact_group_precedence_over_wildcard() -> None:
    """Specific crawler group must take precedence over wildcard '*'."""
    body = f"""
    User-agent: *
    Disallow: /general-blocked
    Disallow: /shared

    User-agent: {DEFAULT_USER_AGENT}
    Disallow: /crawler-blocked
    Allow: /shared
    """
    parsed = parse_robots_txt(body)

    # For the specific crawler:
    # /crawler-blocked is disallowed
    assert (
        is_path_allowed(parsed, "/crawler-blocked", user_agent=DEFAULT_USER_AGENT)
        is False
    )
    # /shared is allowed by specific rule
    assert is_path_allowed(parsed, "/shared", user_agent=DEFAULT_USER_AGENT) is True
    # /general-blocked is NOT in crawler's group, so crawler can access it
    assert (
        is_path_allowed(parsed, "/general-blocked", user_agent=DEFAULT_USER_AGENT)
        is True
    )

    # For another bot:
    # /general-blocked is disallowed by wildcard
    assert is_path_allowed(parsed, "/general-blocked", user_agent="other-bot") is False
    # /shared is disallowed by wildcard
    assert is_path_allowed(parsed, "/shared", user_agent="other-bot") is False
    # /crawler-blocked is NOT in wildcard group, so other bot can access it
    assert is_path_allowed(parsed, "/crawler-blocked", user_agent="other-bot") is True


def test_multiple_user_agents_in_one_group() -> None:
    body = f"""
    User-agent: {DEFAULT_USER_AGENT}
    User-agent: googlebot
    User-agent: bingbot
    Disallow: /private
    """
    parsed = parse_robots_txt(body)
    assert len(parsed.groups) == 1
    assert len(parsed.groups[0].user_agents) == 3
    assert is_path_allowed(parsed, "/private", user_agent=DEFAULT_USER_AGENT) is False
    assert is_path_allowed(parsed, "/private", user_agent="googlebot") is False
    assert is_path_allowed(parsed, "/private", user_agent="bingbot") is False
    assert is_path_allowed(parsed, "/private", user_agent="unlisted-bot") is True


# =============================================================================
# 9. Disallow and Allow Rules Semantics (Blocker 1 Fixes)
# =============================================================================


def test_disallow_slash_blocks_everything() -> None:
    body = "User-agent: *\nDisallow: /"
    parsed = parse_robots_txt(body)
    assert is_path_allowed(parsed, "/") is False
    assert is_path_allowed(parsed, "/about") is False
    assert is_path_allowed(parsed, "/deep/path/page.html") is False


def test_disallow_specific_path() -> None:
    body = "User-agent: *\nDisallow: /private"
    parsed = parse_robots_txt(body)
    assert is_path_allowed(parsed, "/private") is False
    assert is_path_allowed(parsed, "/private/") is False
    assert is_path_allowed(parsed, "/private/data") is False
    assert is_path_allowed(parsed, "/public") is True
    assert is_path_allowed(parsed, "/") is True


def test_empty_disallow_does_not_clear_prior_disallows() -> None:
    """Empty Disallow: must NOT erase or replace earlier Disallow rules in the group."""
    body = """
    User-agent: *
    Disallow: /private
    Disallow:
    """
    decision = evaluate_robots_response(200, body)
    assert decision.action == RobotsAction.PARSE_AND_OBEY
    assert is_path_allowed(decision, "/private") is False
    assert is_path_allowed(decision, "/public") is True


def test_empty_disallow_by_itself() -> None:
    """Empty Disallow by itself imposes no restriction; public paths are allowed."""
    body = """
    User-agent: *
    Disallow:
    """
    decision = evaluate_robots_response(200, body)
    assert decision.action == RobotsAction.PARSE_AND_OBEY
    assert is_path_allowed(decision, "/public") is True
    assert is_path_allowed(decision, "/anything") is True


def test_allow_override() -> None:
    body = """
    User-agent: *
    Disallow: /admin
    Allow: /admin/public
    """
    parsed = parse_robots_txt(body)
    assert is_path_allowed(parsed, "/admin/secret") is False
    assert is_path_allowed(parsed, "/admin/public") is True
    assert is_path_allowed(parsed, "/admin/public/page.html") is True


def test_longest_matching_rule_precedence() -> None:
    """The rule with the longest path pattern wins."""
    body = """
    User-agent: *
    Disallow: /a/b/c
    Allow: /a/b
    Disallow: /a
    """
    parsed = parse_robots_txt(body)
    # /a/b/c/d matches all 3; longest is /a/b/c (len 6, Disallow) -> Disallowed
    assert is_path_allowed(parsed, "/a/b/c/d") is False
    # /a/b/other matches /a/b (len 4, Allow) and /a (len 2, Disallow) -> Allowed
    assert is_path_allowed(parsed, "/a/b/other") is True
    # /a/other matches /a (len 2, Disallow) -> Disallowed
    assert is_path_allowed(parsed, "/a/other") is False


def test_tie_between_allow_and_disallow_favors_allow() -> None:
    """When Allow and Disallow have equal length, Allow wins."""
    body = """
    User-agent: *
    Disallow: /path
    Allow: /path
    """
    parsed = parse_robots_txt(body)
    assert is_path_allowed(parsed, "/path") is True
    assert is_path_allowed(parsed, "/path/extra") is True


def test_path_case_is_preserved() -> None:
    """Path comparison must be case-sensitive."""
    body = """
    User-agent: *
    Disallow: /Private
    """
    parsed = parse_robots_txt(body)
    assert is_path_allowed(parsed, "/Private") is False
    assert is_path_allowed(parsed, "/Private/data") is False
    assert is_path_allowed(parsed, "/private") is True
    assert is_path_allowed(parsed, "/PRIVATE") is True


# =============================================================================
# 10. Parser Edge Cases: Comments, Formatting, Malformed Lines (Blocker 2 Fixes)
# =============================================================================


def test_comments_and_blank_lines() -> None:
    body = """
    # This is a full comment line
    User-agent: * # inline comment
    
    # Another comment
    Disallow: /blocked # inline comment 2
    """
    parsed = parse_robots_txt(body)
    assert len(parsed.groups) == 1
    assert parsed.groups[0].user_agents == ("*",)
    assert is_path_allowed(parsed, "/blocked") is False
    assert is_path_allowed(parsed, "/open") is True


def test_crlf_line_breaks() -> None:
    body = "User-agent: *\r\nDisallow: /crlf-blocked\r\nAllow: /crlf-allowed\r\n"
    parsed = parse_robots_txt(body)
    assert is_path_allowed(parsed, "/crlf-blocked") is False
    assert is_path_allowed(parsed, "/crlf-allowed") is True


def test_directive_names_case_insensitive() -> None:
    body = """
    USER-AGENT: *
    disallow: /no
    AlLoW: /no/yes
    """
    parsed = parse_robots_txt(body)
    assert is_path_allowed(parsed, "/no") is False
    assert is_path_allowed(parsed, "/no/yes") is True


def test_unknown_directives_preserved_without_crashing() -> None:
    body = """
    User-agent: *
    Crawl-delay: 5
    Disallow: /bad
    Request-rate: 1/5s
    Sitemap: https://bitmesra.ac.in/sitemap.xml
    """
    parsed = parse_robots_txt(body)
    assert is_path_allowed(parsed, "/bad") is False
    assert "https://bitmesra.ac.in/sitemap.xml" in parsed.sitemaps
    assert any("crawl-delay" in w for w in parsed.warnings)
    assert any("request-rate" in w for w in parsed.warnings)


def test_malformed_syntax_triggers_conservative_review() -> None:
    """HTTP 200 with syntax errors must result in REVIEW and disallow crawling."""
    body = """
    User-agent: *
    THIS LINE HAS NO COLON
    Disallow: /private
    """
    parsed = parse_robots_txt(body)
    assert parsed.has_syntax_errors is True
    assert any("malformed_line" in w for w in parsed.warnings)

    decision = evaluate_robots_response(200, body)
    assert decision.action == RobotsAction.REVIEW
    assert decision.availability == RobotsAvailability.AVAILABLE
    assert "syntax_errors_present" in decision.reasons
    assert len(decision.warnings) > 0
    # Must NOT permit crawling!
    assert is_path_allowed(decision, "/private") is False
    assert is_path_allowed(decision, "/public") is False


def test_file_with_no_valid_robots_directives_triggers_review() -> None:
    """File with no valid directives triggers REVIEW and rejects crawling."""
    body = "THIS FILE HAS NO VALID ROBOTS DIRECTIVES"
    decision = evaluate_robots_response(200, body)
    assert decision.action == RobotsAction.REVIEW
    assert decision.availability == RobotsAvailability.AVAILABLE
    assert is_path_allowed(decision, "/public") is False
    assert is_path_allowed(decision, "/anything") is False


def test_valid_robots_remains_parse_and_obey() -> None:
    """A cleanly formatted robots.txt must remain PARSE_AND_OBEY."""
    body = """
    User-agent: *
    Disallow: /private
    """
    decision = evaluate_robots_response(200, body)
    assert decision.action == RobotsAction.PARSE_AND_OBEY
    assert is_path_allowed(decision, "/private") is False
    assert is_path_allowed(decision, "/public") is True


def test_rule_without_user_agent_triggers_review() -> None:
    body = """
    Disallow: /orphan
    User-agent: *
    Disallow: /proper
    """
    decision = evaluate_robots_response(200, body)
    assert decision.action == RobotsAction.REVIEW
    assert any("rule_without_user_agent" in w for w in decision.warnings)
    assert is_path_allowed(decision, "/proper") is False
    assert is_path_allowed(decision, "/public") is False


# =============================================================================
# 11. Determinism and Immutability
# =============================================================================


def test_immutability() -> None:
    decision = evaluate_robots_response(200, "User-agent: *\nDisallow: /")
    assert isinstance(decision, RobotsDecision)
    with pytest.raises(FrozenInstanceError):
        decision.action = RobotsAction.BACK_OFF  # type: ignore[misc]


def test_repeated_evaluation_determinism() -> None:
    body = "User-agent: *\nDisallow: /a\nAllow: /a/b"
    d1 = evaluate_robots_response(200, body)
    d2 = evaluate_robots_response(200, body)
    assert d1 == d2
    assert hash(d1) == hash(d2)


def test_model_field_types() -> None:
    rule = PathRule(path_pattern="/test", is_allow=False)
    assert rule.path_pattern == "/test"
    assert rule.is_allow is False

    group = AgentGroup(user_agents=("*",), rules=(rule,))
    assert group.user_agents == ("*",)
    assert group.rules == (rule,)

    parsed = ParsedRobots(
        raw_text="",
        groups=(group,),
        sitemaps=(),
        warnings=(),
        has_syntax_errors=False,
    )
    assert len(parsed.groups) == 1

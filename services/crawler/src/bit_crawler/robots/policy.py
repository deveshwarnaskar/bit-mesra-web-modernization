"""Deterministic, offline robots.txt decision policy (CRAWL-008).

Interprets observed robots HTTP response outcomes, enforces master-spec
state transitions, and evaluates path access using deterministic rule precedence.

Zero network access, zero database operations, and strictly pure.
"""

from __future__ import annotations

from bit_crawler.robots.models import (
    AgentGroup,
    ParsedRobots,
    PathRule,
    RobotsAction,
    RobotsAvailability,
    RobotsDecision,
)
from bit_crawler.robots.parser import DEFAULT_USER_AGENT, parse_robots_txt


def _is_path_allowed_by_rules(
    parsed: ParsedRobots,
    path: str,
    *,
    user_agent: str = DEFAULT_USER_AGENT,
) -> bool:
    """Evaluate path against matching user-agent rules in ParsedRobots.

    Precedence:
        1. Specific user-agent group matching takes precedence over wildcard '*'.
        2. Within the active group, the matching rule with the longest path
           pattern wins.
        3. If matching Allow and Disallow rules tie in length, Allow wins.
        4. If no rules match, access is allowed by default.
        5. Path comparisons are case-sensitive.
    """
    normalized_agent = user_agent.strip().lower()

    # 1. Select matching group(s)
    # Check for exact user-agent match first
    specific_groups: list[AgentGroup] = [
        g for g in parsed.groups if normalized_agent in g.user_agents
    ]

    if specific_groups:
        active_rules: list[PathRule] = [
            rule for g in specific_groups for rule in g.rules
        ]
    else:
        # Fallback to wildcard '*'
        wildcard_groups: list[AgentGroup] = [
            g for g in parsed.groups if "*" in g.user_agents
        ]
        if wildcard_groups:
            active_rules = [rule for g in wildcard_groups for rule in g.rules]
        else:
            # No matching group found in robots.txt -> default allowed
            return True

    if not active_rules:
        return True

    # 2. Match rules against path (case-sensitive)
    matching_candidates: list[tuple[int, bool, PathRule]] = []
    for rule in active_rules:
        pattern = rule.path_pattern
        if pattern == "":
            # Empty pattern matches with length 0
            matching_candidates.append((0, rule.is_allow, rule))
        elif pattern.endswith("$"):
            prefix = pattern[:-1]
            if path == prefix:
                matching_candidates.append((len(pattern), rule.is_allow, rule))
        else:
            if path.startswith(pattern):
                matching_candidates.append((len(pattern), rule.is_allow, rule))

    if not matching_candidates:
        return True

    # 3. Longest match wins. Ties broken by least restrictive (Allow wins)
    max_len = max(c[0] for c in matching_candidates)
    top_candidates = [c for c in matching_candidates if c[0] == max_len]

    # If any tied top candidate is Allow, Allow wins
    if any(c[1] for c in top_candidates):
        return True

    return False


def is_path_allowed(
    target: RobotsDecision | ParsedRobots | None,
    path: str,
    *,
    user_agent: str = DEFAULT_USER_AGENT,
) -> bool:
    """Determine whether path is allowed under the evaluated robots policy.

    Safety Invariant:
        A failed robots evaluation (5xx, 401, 403, 429, network failure,
        syntax errors / review required, or None) NEVER grants unrestricted
        crawling permission; it returns False.
    """
    if target is None:
        return False

    if isinstance(target, RobotsDecision):
        if target.action == RobotsAction.PARSE_AND_OBEY:
            if target.parsed_robots is None or target.parsed_robots.has_syntax_errors:
                return False
            return _is_path_allowed_by_rules(
                target.parsed_robots, path, user_agent=user_agent
            )
        elif target.action == RobotsAction.CONTINUE_PUBLIC_ONLY:
            # Missing robots (404/410) imposes no robots disallow restrictions;
            # crawler proceeds bounded by the public scope policy.
            return True
        else:
            # STOP_HOST_REVIEW, BACK_OFF, REVIEW -> access disallowed
            return False

    if target.has_syntax_errors:
        return False

    return _is_path_allowed_by_rules(target, path, user_agent=user_agent)


def evaluate_robots_response(
    status_code: int,
    body: str | bytes | None = None,
    *,
    retry_after: str | None = None,
) -> RobotsDecision:
    """Evaluate an observed robots.txt HTTP response deterministically.

    Master Spec Transition Rules:
        - HTTP 200: Parse supplied body and obey parsed rules if valid. If syntax
          errors or malformed directives are present, conservatively return REVIEW
          to prevent unrestricted crawl permission.
        - HTTP 404 / 410: Record missing; continue with public-only policy.
        - HTTP 401 / 403: Stop host; mark review-required.
        - HTTP 429: Stop host / back off; preserve Retry-After if supplied.
        - HTTP 500-599: Stop host; require human review.
        - Unexpected HTTP status: Conservative review-required.

    Safety Invariant:
        No HTTP failure or parse error silently becomes unrestricted crawling.
    """
    # 1. HTTP 200: Parse and obey (or conservative Review if syntax errors)
    if status_code == 200:
        body_content = body if body is not None else ""
        parsed = parse_robots_txt(body_content)
        reasons: list[str] = ["http_200", "robots_available"]

        if parsed.has_syntax_errors:
            reasons.append("syntax_errors_present")
            return RobotsDecision(
                action=RobotsAction.REVIEW,
                availability=RobotsAvailability.AVAILABLE,
                status_code=200,
                reasons=tuple(reasons),
                retry_after=None,
                parsed_robots=parsed,
                warnings=parsed.warnings,
            )

        return RobotsDecision(
            action=RobotsAction.PARSE_AND_OBEY,
            availability=RobotsAvailability.AVAILABLE,
            status_code=200,
            reasons=tuple(reasons),
            retry_after=None,
            parsed_robots=parsed,
            warnings=parsed.warnings,
        )

    # 2. HTTP 404 / 410: Missing robots -> public-only policy
    if status_code in (404, 410):
        return RobotsDecision(
            action=RobotsAction.CONTINUE_PUBLIC_ONLY,
            availability=RobotsAvailability.MISSING,
            status_code=status_code,
            reasons=("robots_missing", f"http_{status_code}"),
            retry_after=None,
            parsed_robots=None,
            warnings=(),
        )

    # 3. HTTP 401 / 403: Access denied -> stop host review
    if status_code in (401, 403):
        return RobotsDecision(
            action=RobotsAction.STOP_HOST_REVIEW,
            availability=RobotsAvailability.ACCESS_DENIED,
            status_code=status_code,
            reasons=("access_denied", f"http_{status_code}"),
            retry_after=None,
            parsed_robots=None,
            warnings=(),
        )

    # 4. HTTP 429: Rate limited -> back off
    if status_code == 429:
        return RobotsDecision(
            action=RobotsAction.BACK_OFF,
            availability=RobotsAvailability.RATE_LIMITED,
            status_code=429,
            reasons=("rate_limited", "http_429"),
            retry_after=retry_after,
            parsed_robots=None,
            warnings=(),
        )

    # 5. HTTP 500–599: Server error -> stop host human review
    if 500 <= status_code <= 599:
        return RobotsDecision(
            action=RobotsAction.STOP_HOST_REVIEW,
            availability=RobotsAvailability.SERVER_ERROR,
            status_code=status_code,
            reasons=("server_error", f"http_{status_code}"),
            retry_after=None,
            parsed_robots=None,
            warnings=(),
        )

    # 6. Unexpected HTTP status codes -> conservative review
    return RobotsDecision(
        action=RobotsAction.REVIEW,
        availability=RobotsAvailability.UNEXPECTED_STATUS,
        status_code=status_code,
        reasons=("unexpected_status_code", f"http_{status_code}"),
        retry_after=None,
        parsed_robots=None,
        warnings=(),
    )


def evaluate_robots_failure(
    reason: str = "network_failure_after_retries",
) -> RobotsDecision:
    """Evaluate a terminal network failure outcome deterministically."""
    return RobotsDecision(
        action=RobotsAction.REVIEW,
        availability=RobotsAvailability.NETWORK_FAILURE,
        status_code=None,
        reasons=(reason,),
        retry_after=None,
        parsed_robots=None,
        warnings=(),
    )


__all__ = [
    "evaluate_robots_failure",
    "evaluate_robots_response",
    "is_path_allowed",
]

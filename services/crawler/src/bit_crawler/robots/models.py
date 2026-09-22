"""Typed enums and data models for robots.txt evaluation (CRAWL-008).

Immutable, deterministic data models for robots HTTP response evaluation,
rule representation, and access decisions. Pure offline models with zero
networking or persistence.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class RobotsAction(StrEnum):
    """Prescribed crawl pipeline action following robots.txt evaluation."""

    PARSE_AND_OBEY = "parse_and_obey"
    CONTINUE_PUBLIC_ONLY = "continue_public_only"
    STOP_HOST_REVIEW = "stop_host_review"
    BACK_OFF = "back_off"
    REVIEW = "review"


class RobotsAvailability(StrEnum):
    """Categorized availability status of robots.txt for a host."""

    AVAILABLE = "available"
    MISSING = "missing"
    ACCESS_DENIED = "access_denied"
    RATE_LIMITED = "rate_limited"
    SERVER_ERROR = "server_error"
    NETWORK_FAILURE = "network_failure"
    UNEXPECTED_STATUS = "unexpected_status"


@dataclass(frozen=True)
class PathRule:
    """An individual Allow or Disallow rule with a path pattern.

    ``is_allow`` is True for Allow rules, False for Disallow rules.
    Path patterns preserve exact character casing.
    """

    path_pattern: str
    is_allow: bool


@dataclass(frozen=True)
class AgentGroup:
    """A collection of rules applied to specified user-agent tokens."""

    user_agents: tuple[str, ...]
    rules: tuple[PathRule, ...]


@dataclass(frozen=True)
class ParsedRobots:
    """Immutable outcome of parsing robots.txt content."""

    raw_text: str
    groups: tuple[AgentGroup, ...]
    sitemaps: tuple[str, ...]
    warnings: tuple[str, ...]
    has_syntax_errors: bool


@dataclass(frozen=True)
class RobotsDecision:
    """Immutable evaluation decision for a host's robots.txt outcome.

    ``action`` prescribes the crawler pipeline behavior.
    ``availability`` classifies the HTTP or network availability state.
    ``status_code`` records the HTTP response status code if observed.
    ``reasons`` contains deterministic machine-readable reason tags.
    ``retry_after`` preserves caller-supplied Retry-After header string.
    ``parsed_robots`` holds the parsed rules when HTTP 200 succeeds.
    ``warnings`` surfaces any parser warnings or anomalies.
    """

    action: RobotsAction
    availability: RobotsAvailability
    status_code: int | None
    reasons: tuple[str, ...]
    retry_after: str | None
    parsed_robots: ParsedRobots | None
    warnings: tuple[str, ...]


__all__ = [
    "AgentGroup",
    "ParsedRobots",
    "PathRule",
    "RobotsAction",
    "RobotsAvailability",
    "RobotsDecision",
]

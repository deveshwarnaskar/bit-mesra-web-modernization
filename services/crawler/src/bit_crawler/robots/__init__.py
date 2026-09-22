"""Deterministic, offline robots.txt decision policy and parser (CRAWL-008).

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
from bit_crawler.robots.policy import (
    evaluate_robots_failure,
    evaluate_robots_response,
    is_path_allowed,
)

__all__ = [
    "DEFAULT_USER_AGENT",
    "AgentGroup",
    "ParsedRobots",
    "PathRule",
    "RobotsAction",
    "RobotsAvailability",
    "RobotsDecision",
    "evaluate_robots_failure",
    "evaluate_robots_response",
    "is_path_allowed",
    "parse_robots_txt",
]

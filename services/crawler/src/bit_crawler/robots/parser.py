"""Deterministic, offline parser for robots.txt files (CRAWL-008).

Implements the required subset of robots parsing without network requests.
Parses user-agent groups, Disallow and Allow directives, comments, sitemaps,
and surfaces malformed lines.
"""

from __future__ import annotations

from bit_crawler.robots.models import AgentGroup, ParsedRobots, PathRule

DEFAULT_USER_AGENT = "bit-mesra-modernization-crawler"


def parse_robots_txt(content: str | bytes) -> ParsedRobots:
    """Parse robots.txt text or bytes into an immutable ParsedRobots structure.

    Features:
        - Case-insensitive directive names ('User-agent', 'disallow', 'ALLOW').
        - Case-sensitive path patterns (exact case preserved).
        - Strips comments starting with '#' and handles blank lines.
        - Supports CRLF and LF line breaks.
        - Handles multiple User-agent lines sharing a single rule group.
        - Multiple rule groups separated by new User-agent lines.
        - Empty 'Disallow:' contributes no restriction and does not erase prior rules.
        - Unknown directives safely recorded in warnings without crashing.
        - Malformed lines (missing colon or agent) flagged as syntax errors.
        - Zero network access.
    """
    warnings: list[str] = []
    has_syntax_errors = False

    if isinstance(content, bytes):
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            text = content.decode("utf-8", errors="replace")
            warnings.append("invalid_utf8_encoding")
            has_syntax_errors = True
    else:
        text = content

    groups: list[AgentGroup] = []
    sitemaps: list[str] = []

    current_agents: list[str] = []
    current_rules: list[PathRule] = []
    in_rules_block = False

    def flush_current_group() -> None:
        nonlocal current_agents, current_rules, in_rules_block
        if current_agents:
            groups.append(
                AgentGroup(
                    user_agents=tuple(current_agents),
                    rules=tuple(current_rules),
                )
            )
        current_agents = []
        current_rules = []
        in_rules_block = False

    lines = text.splitlines()
    for line_idx, line in enumerate(lines, start=1):
        # 1. Strip trailing comment and whitespace
        clean_line = line
        if "#" in clean_line:
            clean_line = clean_line.split("#", 1)[0]
        clean_line = clean_line.strip()

        if not clean_line:
            continue

        # 2. Check for colon delimiter
        if ":" not in clean_line:
            warnings.append(f"malformed_line:{line_idx}")
            has_syntax_errors = True
            continue

        parts = clean_line.split(":", 1)
        directive = parts[0].strip().lower()
        value = parts[1].strip()

        # 3. Process directives
        if directive == "user-agent":
            # If we were previously parsing rules in a group, this new User-agent
            # begins a new group block
            if in_rules_block:
                flush_current_group()

            agent_token = value.lower()
            if agent_token:
                current_agents.append(agent_token)
            else:
                warnings.append(f"empty_user_agent:{line_idx}")
                has_syntax_errors = True

        elif directive == "disallow":
            in_rules_block = True
            if not current_agents:
                warnings.append(f"rule_without_user_agent:{line_idx}")
                has_syntax_errors = True
                continue

            if not value:
                # Empty Disallow contributes no restriction and does NOT
                # erase or replace earlier Disallow rules in the group.
                pass
            else:
                current_rules.append(PathRule(path_pattern=value, is_allow=False))

        elif directive == "allow":
            in_rules_block = True
            if not current_agents:
                warnings.append(f"rule_without_user_agent:{line_idx}")
                has_syntax_errors = True
                continue

            if value:
                current_rules.append(PathRule(path_pattern=value, is_allow=True))
            else:
                # Empty Allow has no effect
                pass

        elif directive == "sitemap":
            if value:
                sitemaps.append(value)
            else:
                warnings.append(f"empty_sitemap:{line_idx}")

        else:
            warnings.append(f"unknown_directive:{directive}")

    flush_current_group()

    # If there was non-comment text, but no User-agent directives were ever found:
    has_any_user_agent = any(g.user_agents for g in groups)
    has_non_comment_lines = any(line.split("#", 1)[0].strip() for line in lines)
    if has_non_comment_lines and not has_any_user_agent:
        warnings.append("no_user_agent_groups_found")
        has_syntax_errors = True

    return ParsedRobots(
        raw_text=text,
        groups=tuple(groups),
        sitemaps=tuple(sitemaps),
        warnings=tuple(warnings),
        has_syntax_errors=has_syntax_errors,
    )


__all__ = [
    "DEFAULT_USER_AGENT",
    "parse_robots_txt",
]

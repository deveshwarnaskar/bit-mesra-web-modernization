"""Typed enums and data models for scope policy evaluation (CRAWL-007).

These models are immutable and deterministic. They classify a URL's
scope before any HTTP fetching or persistence occurs.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from bit_crawler.registry.enums import UrlClassification


class HostScope(StrEnum):
    """Scope category of the URL's host."""

    ALLOWED = "allowed"
    DISALLOWED_SUBDOMAIN = "disallowed_subdomain"
    EXTERNAL = "external"
    MALFORMED = "malformed"


class ScopeAction(StrEnum):
    """Next crawl pipeline action prescribed by the scope policy."""

    FETCH_CANDIDATE = "fetch_candidate"
    REGISTER_ONLY = "register_only"
    IGNORE_CONTENT = "ignore_content"
    REVIEW = "review"


@dataclass(frozen=True)
class ScopeDecision:
    """Immutable outcome of scope policy evaluation on a URL.

    ``raw_url`` is always the caller-supplied raw string.
    ``normalized_url`` is the canonical HTTP(S) identity if successfully normalized.
    ``host_scope`` categorizes the host relationship to the crawl boundary.
    ``classification`` is the coarse UrlClassification enum.
    ``action`` is the prescribed ScopeAction.
    ``reasons`` is a deterministic tuple of machine-readable reason strings.
    """

    raw_url: str
    normalized_url: str | None
    host_scope: HostScope
    classification: UrlClassification
    action: ScopeAction
    reasons: tuple[str, ...]


__all__ = [
    "HostScope",
    "ScopeAction",
    "ScopeDecision",
]

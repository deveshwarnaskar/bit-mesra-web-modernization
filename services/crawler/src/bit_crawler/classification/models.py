"""Data models for deterministic URL classification (CRAWL-014)."""

from __future__ import annotations

from dataclasses import dataclass

from bit_crawler.registry.enums import UrlClassification


@dataclass(frozen=True)
class ClassificationDecision:
    """Immutable outcome of URL classification registry evaluation.

    Attributes:
        raw_url: Exact caller-supplied raw URL.
        normalized_url: Canonical HTTP(S) identity if successfully normalized.
        classification: Coarse UrlClassification enum value.
        route_family: First non-empty decoded path segment for internal pages,
            preserving exact source casing, or None.
        known_route_family: True if route_family is in the known route family registry.
        is_template_junk_candidate: True if matching a template junk evidence filename.
        content_type_hint: URL-evidence-based content hint ('document', 'image',
            'style_or_font', 'script', 'page') or None.
        reasons: Deterministic tuple of machine-readable classification reason codes.
    """

    raw_url: str
    normalized_url: str | None
    classification: UrlClassification
    route_family: str | None
    known_route_family: bool
    is_template_junk_candidate: bool
    content_type_hint: str | None
    reasons: tuple[str, ...]


__all__ = ["ClassificationDecision"]

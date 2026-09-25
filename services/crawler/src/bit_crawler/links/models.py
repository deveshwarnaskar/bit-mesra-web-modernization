"""Data models for HTML link extraction (CRAWL-011)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExtractedLink:
    """Immutable record of an anchor link extracted from HTML source evidence.

    Preserves exact raw href attribute value alongside deterministically
    resolved destination against the document base, anchor text, rel tokens,
    and target attribute.
    """

    source_url: str
    raw_href: str
    resolved_destination: str
    anchor_text: str
    rel: tuple[str, ...]
    target: str | None

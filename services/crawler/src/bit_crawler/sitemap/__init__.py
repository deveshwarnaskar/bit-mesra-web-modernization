"""Deterministic offline sitemap parsing (CRAWL-005).

The parser accepts sitemap XML content supplied by the caller and returns an
immutable typed result. It performs no network I/O; fetching or recursively
parsing a referenced child sitemap belongs to a later ticket. Source evidence
(``raw_loc``, ``raw_lastmod``, source order) is preserved verbatim, duplicates
are never deduplicated, and ``normalize_url`` results are attached only as an
explicit derived field.
"""

from __future__ import annotations

from bit_crawler.sitemap.models import (
    SitemapDocumentType,
    SitemapIndexRecord,
    SitemapParseResult,
    SitemapUrlRecord,
)
from bit_crawler.sitemap.parser import parse_sitemap

__all__ = [
    "SitemapDocumentType",
    "SitemapIndexRecord",
    "SitemapParseResult",
    "SitemapUrlRecord",
    "parse_sitemap",
]

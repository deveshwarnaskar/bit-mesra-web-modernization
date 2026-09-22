"""Immutable typed result models for deterministic sitemap parsing (CRAWL-005).

The parser only ever inspects XML content supplied by the caller to
``parse_sitemap``. These records preserve source evidence exactly and attach
URL normalization only as an explicit derived result. ``urlset`` records and
``sitemapindex`` records are kept as distinct types so the pipeline never
confuses a sitemap index child with a page URL.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from bit_crawler.normalization import UrlNormalizationResult


class SitemapDocumentType(StrEnum):
    """Kind of document the parser accepted (or tried to accept).

    ``UNSUPPORTED`` covers both a structurally valid XML document whose root
    element is neither ``urlset`` nor ``sitemapindex``, and documents that
    could not be parsed as XML at all. The ``document_warnings`` on the result
    distinguish ``unsupported_root`` from ``malformed_xml``.
    """

    URLSET = "urlset"
    SITEMAPINDEX = "sitemapindex"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class SitemapUrlRecord:
    """One ``<url>`` entry from a ``urlset`` document.

    ``raw_loc`` and ``raw_lastmod`` are the exact source texts (value ``""`` or
    ``None`` respectively when the source element is missing). ``normalization``
    holds the conservative identity result for ``raw_loc``; it is derived and
    never replaces ``raw_loc``. Duplicate records are never deduplicated.
    """

    record_index: int
    raw_loc: str
    raw_lastmod: str | None
    normalization: UrlNormalizationResult
    review_required: bool
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class SitemapIndexRecord:
    """One ``<sitemap>`` child entry from a ``sitemapindex`` document.

    This models the child sitemap reference itself (its ``loc`` and optional
    ``lastmod``), not a page URL. Fetching or recursively parsing the
    referenced child sitemap is explicitly out of scope for CRAWL-005.
    """

    record_index: int
    raw_loc: str
    raw_lastmod: str | None
    normalization: UrlNormalizationResult
    review_required: bool
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class SitemapParseResult:
    """Deterministic outcome of parsing one sitemap document.

    Exactly one record collection is populated per ``document_type``:
    ``url_records`` for ``URLSET`` and ``index_records`` for ``SITEMAPINDEX``.
    ``document_warnings`` carries whole-document issues (``unsupported_root``,
    ``malformed_xml``, ``doctype_declared``) while record-level issues live on
    the individual records.
    """

    document_type: SitemapDocumentType
    url_records: tuple[SitemapUrlRecord, ...] = ()
    index_records: tuple[SitemapIndexRecord, ...] = ()
    document_warnings: tuple[str, ...] = ()


__all__ = [
    "SitemapDocumentType",
    "SitemapIndexRecord",
    "SitemapParseResult",
    "SitemapUrlRecord",
]

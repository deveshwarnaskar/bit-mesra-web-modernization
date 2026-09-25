"""Deterministic offline HTML link extraction for crawler discovery (CRAWL-011)."""

from __future__ import annotations

from bit_crawler.links.errors import InvalidSourceUrlError, LinkExtractorError
from bit_crawler.links.extractor import (
    SUPPORTED_SOURCE_SCHEMES,
    extract_links,
    validate_source_url,
)
from bit_crawler.links.models import ExtractedLink

__all__ = [
    "SUPPORTED_SOURCE_SCHEMES",
    "ExtractedLink",
    "InvalidSourceUrlError",
    "LinkExtractorError",
    "extract_links",
    "validate_source_url",
]

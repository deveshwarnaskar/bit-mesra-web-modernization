"""Exceptions for HTML link extraction (CRAWL-011)."""

from __future__ import annotations


class LinkExtractorError(Exception):
    """Base exception for all link extractor errors."""


class InvalidSourceUrlError(LinkExtractorError):
    """Raised when source_url is not a usable absolute HTTP/HTTPS URL."""

"""Typed enums for the URL registry (CRAWL-003).

Enum string values must exactly match the database CHECK constraint values.
"""

from __future__ import annotations

from enum import StrEnum


class CrawlRunStatus(StrEnum):
    """Lifecycle status of a ``crawl_runs`` row."""

    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REVIEW_REQUIRED = "review_required"


class UrlClassification(StrEnum):
    """Coarse discovery classification of a URL (classification, not disposition).

    These values are content classifications only. They must not be confused
    with migration dispositions such as ``MIGRATE`` / ``REDIRECT`` /
    ``ARCHIVE`` / ``REVIEW`` which belong to Gate 5 migration mapping.
    """

    UNKNOWN = "unknown"
    PAGE = "page"
    DOCUMENT = "document"
    ASSET = "asset"
    EXTERNAL_REFERENCE = "external_reference"
    EXTERNAL_SERVICE = "external_service"
    PROTECTED_SERVICE = "protected_service"
    LEGACY_TEMPLATE_JUNK_CANDIDATE = "legacy_template_junk_candidate"
    MALFORMED = "malformed"
    OTHER = "other"


class CrawlState(StrEnum):
    """State of a URL within the crawl pipeline."""

    PENDING = "pending"
    QUEUED = "queued"
    FETCHING = "fetching"
    FETCHED = "fetched"
    FAILED_RETRYABLE = "failed_retryable"
    FAILED_TERMINAL = "failed_terminal"
    EXCLUDED = "excluded"
    REVIEW_REQUIRED = "review_required"


class DiscoverySourceType(StrEnum):
    """How a URL was first observed (discovery provenance source)."""

    OFFICIAL_SITEMAP = "official_sitemap"
    RECON_OUTLINK_EXPORT = "recon_outlink_export"
    HOMEPAGE_MANUAL_SEED = "homepage_manual_seed"
    CRAWLER_INTERNAL_LINK = "crawler_internal_link"
    REDIRECT_DESTINATION = "redirect_destination"
    MANUAL_REVIEW_SEED = "manual_review_seed"


__all__ = [
    "CrawlRunStatus",
    "DiscoverySourceType",
    "UrlClassification",
    "CrawlState",
]

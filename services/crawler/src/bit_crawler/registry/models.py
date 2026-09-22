"""Frozen dataclass record models for the URL registry (CRAWL-003).

Callers never receive raw tuples from the registry repository; they receive
immutable typed records corresponding to persisted rows.
"""

from __future__ import annotations

from dataclasses import dataclass

from bit_crawler.registry.enums import (
    CrawlRunStatus,
    CrawlState,
    DiscoverySourceType,
    UrlClassification,
)


@dataclass(frozen=True)
class CrawlRun:
    """A persisted ``crawl_runs`` row."""

    id: int
    created_at: str
    status: CrawlRunStatus
    config_json: str
    started_at: str | None
    finished_at: str | None
    notes: str | None


@dataclass(frozen=True)
class UrlRecord:
    """A persisted ``urls`` row (one row per normalized identity)."""

    id: int
    raw_url: str
    normalized_url: str
    scheme: str
    host: str
    path: str
    query: str
    classification: UrlClassification
    crawl_state: CrawlState
    http_status: int | None
    content_type: str | None
    final_url: str | None
    content_hash: str | None
    first_seen_at: str
    last_seen_at: str
    fetched_at: str | None
    fetch_count: int
    error_code: str | None
    error_detail: str | None


@dataclass(frozen=True)
class DiscoveryRecord:
    """A persisted ``discoveries`` row (one observation event)."""

    id: int
    url_id: int
    source_type: DiscoverySourceType
    discovered_raw_url: str
    discovered_at: str
    crawl_run_id: int | None
    source_ref: str
    parent_url_id: int | None


__all__ = ["CrawlRun", "DiscoveryRecord", "UrlRecord"]

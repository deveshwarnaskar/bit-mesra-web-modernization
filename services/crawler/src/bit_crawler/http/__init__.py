"""Safe, controlled HTTP transport layer for crawler operations (CRAWL-009).

This package provides safe, offline-by-default HTTP fetching bounded strictly
by CRAWL-007 scope policies, CRAWL-008 robots decisions, and project-wide
concurrency, timeout, and rate-limiting invariants.

Zero database persistence, zero form submissions, zero automatic redirects,
and zero credential handling.
"""

from __future__ import annotations

from bit_crawler.http.fetcher import RateLimiter, SafeFetcher
from bit_crawler.http.models import (
    DEFAULT_ALLOWED_HOST,
    DEFAULT_CONCURRENCY,
    DEFAULT_MAX_RETRIES,
    DEFAULT_REQUESTS_PER_SECOND,
    DEFAULT_TIMEOUT_SECONDS,
    SAFE_RESPONSE_HEADERS,
    CaseInsensitiveMapping,
    FetchConfig,
    FetcherError,
    FetchResult,
    LiveNetworkDisabledError,
    MethodNotAllowedError,
    RobotsBlockedError,
    ScopeBlockedError,
    TransportFailureError,
)

__all__ = [
    "DEFAULT_ALLOWED_HOST",
    "DEFAULT_CONCURRENCY",
    "DEFAULT_MAX_RETRIES",
    "DEFAULT_REQUESTS_PER_SECOND",
    "DEFAULT_TIMEOUT_SECONDS",
    "SAFE_RESPONSE_HEADERS",
    "CaseInsensitiveMapping",
    "FetchConfig",
    "FetchResult",
    "FetcherError",
    "LiveNetworkDisabledError",
    "MethodNotAllowedError",
    "RateLimiter",
    "RobotsBlockedError",
    "SafeFetcher",
    "ScopeBlockedError",
    "TransportFailureError",
]

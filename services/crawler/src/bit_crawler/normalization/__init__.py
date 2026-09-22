"""Conservative, deterministic URL identity normalization (CRAWL-004).

This module derives a canonical HTTP(S) identity for a URL without ever
rewriting the caller's raw source spelling. Normalization is identity-only:
it never decides whether a host is in scope, crawlable, protected, internal,
or external (host-scope policy is a later ticket), and it never classifies the
destination. Malformed or ambiguous input is surfaced as review-required with
machine-readable warnings instead of being silently repaired.
"""

from __future__ import annotations

from bit_crawler.normalization.url import UrlNormalizationResult, normalize_url

__all__ = ["UrlNormalizationResult", "normalize_url"]

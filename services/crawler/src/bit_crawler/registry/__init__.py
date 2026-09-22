"""URL registry: crawl runs, canonical URL identity, and discovery provenance.

CRAWL-003 adds the durable persistence foundation for the crawler pipeline:
``crawl_runs``, ``urls``, and ``discoveries``. No network code lives here.
"""

from __future__ import annotations

from bit_crawler.registry.enums import (
    CrawlRunStatus,
    CrawlState,
    DiscoverySourceType,
    UrlClassification,
)
from bit_crawler.registry.models import CrawlRun, DiscoveryRecord, UrlRecord
from bit_crawler.registry.repository import RegistryRepository
from bit_crawler.registry.validation import (
    RegistryError,
    RegistryNotFoundError,
    RegistryValidationError,
)

__all__ = [
    "CrawlRun",
    "CrawlRunStatus",
    "CrawlState",
    "DiscoveryRecord",
    "DiscoverySourceType",
    "RegistryError",
    "RegistryNotFoundError",
    "RegistryRepository",
    "RegistryValidationError",
    "UrlClassification",
    "UrlRecord",
]

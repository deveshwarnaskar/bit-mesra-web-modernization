"""Database layer for the crawler (CRAWL-002).

Exposes the explicit-transaction SQLite connection helpers and the
deterministic migration runner.
"""

from __future__ import annotations

from bit_crawler.db.connection import connect_database, managed_connection
from bit_crawler.db.migrations import (
    Migration,
    MigrationDiscoveryError,
    MigrationError,
    MigrationIntegrityError,
    MigrationResult,
    discover_migrations,
    migrate,
)

__all__ = [
    "Migration",
    "MigrationDiscoveryError",
    "MigrationError",
    "MigrationIntegrityError",
    "MigrationResult",
    "connect_database",
    "discover_migrations",
    "managed_connection",
    "migrate",
]

"""SQLite connection management for the crawler (CRAWL-002).

Connections use Python 3.12+ explicit transaction control (``autocommit=True``).
No module-level connection state exists; every caller receives its own
:class:`sqlite3.Connection`.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

__all__ = ["connect_database", "managed_connection"]


def connect_database(path: str | Path) -> sqlite3.Connection:
    """Open a SQLite connection with explicit transaction handling.

    ``autocommit=True`` selects the modern sqlite3 transaction mode where the
    driver performs no implicit BEGIN/COMMIT around statements. Callers or the
    migration runner issue explicit ``BEGIN`` / ``COMMIT`` / ``ROLLBACK``.
    Foreign key enforcement is enabled per connection.
    """
    connection = sqlite3.connect(str(path), autocommit=True)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def managed_connection(path: str | Path) -> Iterator[sqlite3.Connection]:
    """Yield a managed connection and close it deterministically on exit."""
    connection = connect_database(path)
    try:
        yield connection
    finally:
        connection.close()

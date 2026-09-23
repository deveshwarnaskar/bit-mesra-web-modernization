"""Exceptions for immutable content-addressed snapshot storage (CRAWL-010)."""

from __future__ import annotations


class SnapshotStoreError(Exception):
    """Base exception for all snapshot store operations."""


class SnapshotIntegrityError(SnapshotStoreError):
    """Raised when an existing snapshot body or metadata file has mismatched data."""


class InvalidRunIdError(SnapshotStoreError):
    """Raised when a run_id violates path safety invariants."""


class UnsupportedSnapshotError(SnapshotStoreError):
    """Raised when a FetchResult cannot be stored as an HTML snapshot."""

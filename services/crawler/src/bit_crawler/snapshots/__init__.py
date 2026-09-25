"""Immutable content-addressed snapshot storage for crawler evidence (CRAWL-010)."""

from __future__ import annotations

from bit_crawler.snapshots.errors import (
    InvalidRunIdError,
    InvalidSnapshotHashError,
    SnapshotIntegrityError,
    SnapshotStoreError,
    UnsupportedSnapshotError,
)
from bit_crawler.snapshots.models import SnapshotContentMetadata, SnapshotRecord
from bit_crawler.snapshots.store import (
    RUN_ID_PATTERN,
    SHA256_PATTERN,
    SUPPORTED_MEDIA_TYPES,
    SnapshotStore,
    canonicalize_fetched_at,
    validate_run_id,
    validate_sha256,
)

__all__ = [
    "RUN_ID_PATTERN",
    "SHA256_PATTERN",
    "SUPPORTED_MEDIA_TYPES",
    "InvalidRunIdError",
    "InvalidSnapshotHashError",
    "SnapshotContentMetadata",
    "SnapshotIntegrityError",
    "SnapshotRecord",
    "SnapshotStore",
    "SnapshotStoreError",
    "UnsupportedSnapshotError",
    "canonicalize_fetched_at",
    "validate_run_id",
    "validate_sha256",
]

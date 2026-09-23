"""Data models for immutable content-addressed snapshot storage (CRAWL-010)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class SnapshotContentMetadata:
    """Canonical metadata describing the stored content object itself.

    This sidecar captures intrinsic object properties (hash, byte length, media type)
    and does NOT contain URL-specific observation provenance.
    """

    sha256: str
    byte_length: int
    media_type: str

    def to_dict(self) -> dict[str, Any]:
        """Return the dictionary representation with canonical camelCase keys."""
        return {
            "byteLength": self.byte_length,
            "mediaType": self.media_type,
            "sha256": self.sha256,
        }


@dataclass(frozen=True)
class SnapshotRecord:
    """Immutable record returned upon successful snapshot storage.

    Exposes file paths, content hash, provenance details, and deduplication state.
    All internal state is immutable and non-mutating.
    """

    sha256: str
    body_path: Path
    metadata_path: Path
    manifest_path: Path
    storage_path: str
    deduplicated_body: bool
    run_id: str
    fetched_at: str
    content_metadata: SnapshotContentMetadata

"""Data models, constants, and envelopes for normalized export (CRAWL-025)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SNAPSHOT_KIND = "bit-mesra-public-content-snapshot"
SNAPSHOT_SCHEMA_VERSION = 2
GENERATOR_ID = "bit-crawler-normalized-exporter"
GENERATOR_VERSION = "1.0.0"

COMPATIBILITY_CONTRACT_VERSION = 1
COMPATIBILITY_MIN_READER_CONTRACT_VERSION = 1
COMPATIBILITY_SNAPSHOT_SCHEMA_VERSION = 2
COMPATIBILITY_MIN_READER_SNAPSHOT_SCHEMA_VERSION = 2

COLLECTION_NAMES = (
    "campuses",
    "departments",
    "programs",
    "people",
    "notices",
    "events",
    "news",
    "achievements",
    "publications",
    "documents",
    "genericPages",
)

ENTITY_TYPE_TO_COLLECTION: dict[str, str] = {
    "campus": "campuses",
    "department": "departments",
    "program": "programs",
    "person": "people",
    "notice": "notices",
    "event": "events",
    "news": "news",
    "achievement": "achievements",
    "publication": "publications",
    "document": "documents",
    "generic-page": "genericPages",
}


SOURCE_INTEGRITY_POLICY_STRICT = "strict"
SOURCE_INTEGRITY_POLICY_REVIEW = "review"
VALID_SOURCE_INTEGRITY_POLICIES = (
    SOURCE_INTEGRITY_POLICY_STRICT,
    SOURCE_INTEGRITY_POLICY_REVIEW,
)


@dataclass(frozen=True)
class NormalizedExportConfig:
    """Validated configuration for an export run."""

    db_path: str
    storage_root: str
    run_id: str
    output_dir: str
    generated_at: str
    evidence_manifest_sha256: str
    snapshot_version: int = 1
    evidence_label: str | None = None
    overwrite: bool = False
    source_integrity_policy: str = SOURCE_INTEGRITY_POLICY_STRICT


@dataclass
class ReviewItem:
    """Operational review record for an extracted source or entity."""

    source_url: str
    source_snapshot_id: str
    source_sha256: str
    extractor_id: str
    # review_required | extraction_error | no_entities_extracted
    # | source_integrity_error
    status: str
    entity_id: str | None = None
    entity_type: str | None = None
    confidence: str | None = None
    review_reasons: list[str] = field(default_factory=list)
    error_type: str | None = None
    error_message: str | None = None
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to canonical dictionary payload for review sidecar."""
        data: dict[str, Any] = {
            "sourceUrl": self.source_url,
            "sourceSnapshotId": self.source_snapshot_id,
            "sourceSha256": self.source_sha256,
            "extractorId": self.extractor_id,
            "status": self.status,
        }
        if self.status == "review_required":
            if self.entity_id is not None:
                data["entityId"] = self.entity_id
            if self.entity_type is not None:
                data["entityType"] = self.entity_type
            if self.confidence is not None:
                data["confidence"] = self.confidence
            data["reviewReasons"] = list(self.review_reasons)
        elif self.status == "extraction_error":
            if self.error_type is not None:
                data["errorType"] = self.error_type
            if self.error_message is not None:
                data["errorMessage"] = self.error_message
        elif self.status == "no_entities_extracted":
            if self.reason is not None:
                data["reason"] = self.reason
        elif self.status == "source_integrity_error":
            if self.error_type is not None:
                data["errorType"] = self.error_type
            if self.error_message is not None:
                data["errorMessage"] = self.error_message
        return data

    def sort_key(self) -> tuple[str, str, str, str]:
        """Deterministic sort key: sourceUrl, status, extractorId, entityId."""
        return (
            self.source_url,
            self.status,
            self.extractor_id,
            self.entity_id or "",
        )

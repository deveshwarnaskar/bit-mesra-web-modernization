"""Immutable models for deterministic Gate-5 migration mapping."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class MigrationLedgerConfig:
    db_path: Path
    normalized_snapshot_path: Path
    output_path: Path
    generated_at: str
    overwrite: bool = False


@dataclass(frozen=True)
class EntityRef:
    entity_id: str
    entity_type: str
    slug: str


@dataclass(frozen=True)
class MigrationRecord:
    legacy_url: str
    normalized_legacy_url: str
    source_status: str
    entity_id: str | None
    action: str
    target_route: str | None
    reason: str
    duplicate_group_id: str | None
    review_status: str
    review_notes: str | None

    def to_dict(self) -> dict[str, str | None]:
        return {
            "legacy_url": self.legacy_url,
            "normalized_legacy_url": self.normalized_legacy_url,
            "source_status": self.source_status,
            "entity_id": self.entity_id,
            "action": self.action,
            "target_route": self.target_route,
            "reason": self.reason,
            "duplicate_group_id": self.duplicate_group_id,
            "review_status": self.review_status,
            "review_notes": self.review_notes,
        }


__all__ = [
    "EntityRef",
    "MigrationLedgerConfig",
    "MigrationRecord",
]

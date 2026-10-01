"""Immutable configuration for CRAWL-026 migration parity reporting."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ParityReportConfig:
    db_path: Path
    normalized_snapshot_path: Path
    migration_ledger_path: Path
    output_path: Path
    generated_at: str
    overwrite: bool = False


__all__ = ["ParityReportConfig"]

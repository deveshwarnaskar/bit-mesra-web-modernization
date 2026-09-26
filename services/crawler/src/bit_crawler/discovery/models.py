"""Data models and validation for full discovery orchestration (CRAWL-017)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_RUN_ID_REGEX = re.compile(r"^[a-zA-Z0-9_-]+$")


def validate_discovery_run_id(run_id: str) -> str:
    """Validate that run_id is a safe, alphanumeric identifier."""
    if not isinstance(run_id, str) or not run_id:
        raise ValueError("run_id must be a non-empty string.")
    if not _RUN_ID_REGEX.match(run_id):
        raise ValueError(
            f"Invalid run_id '{run_id}'. Must contain only alphanumeric characters, "
            "dashes, and underscores."
        )
    return run_id


@dataclass(frozen=True)
class DiscoveryConfig:
    """Immutable configuration for Gate 3 full discovery crawl."""

    live: bool
    db_path: Path
    storage_root: Path
    run_id: str
    evidence_dir: Path
    reports_dir: Path
    seeds: tuple[str, ...] = ()
    max_pages_per_invocation: int = 500

    def __post_init__(self) -> None:
        validate_discovery_run_id(self.run_id)
        if self.max_pages_per_invocation <= 0:
            raise ValueError(
                f"max_pages_per_invocation must be a positive integer, "
                f"got {self.max_pages_per_invocation}"
            )


@dataclass(frozen=True)
class DiscoveryRunSummary:
    """Typed execution summary of a Gate 3 full discovery invocation."""

    run_id: str
    content_attempts_this_invocation: int
    successful_html_snapshots: int
    total_registered_urls: int
    fetched: int
    pending: int
    queued: int
    fetching: int
    failed_retryable: int
    failed_terminal: int
    review_required: int
    excluded: int
    document_count: int
    asset_count: int
    external_count: int
    protected_count: int
    template_junk_count: int
    provenance_missing_count: int
    queue_exhausted: bool
    reports_path: Path | None
    stop_reason: str


__all__ = [
    "DiscoveryConfig",
    "DiscoveryRunSummary",
    "validate_discovery_run_id",
]

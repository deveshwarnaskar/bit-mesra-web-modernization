"""Typed models and configuration containers for controlled smoke crawl (CRAWL-016).

Defines immutable configuration with mandatory safety boundary validation
and run summary telemetry.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

RUN_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def validate_smoke_run_id(run_id: str) -> str:
    """Validate run_id against strict alphanumeric safety invariants."""
    if not isinstance(run_id, str) or not RUN_ID_PATTERN.match(run_id):
        raise ValueError(
            f"Invalid run_id '{run_id}'. Must match pattern "
            r"[A-Za-z0-9][A-Za-z0-9._-]{0,127} and contain no path separators."
        )
    if run_id in (".", "..") or "/" in run_id or "\\" in run_id:
        raise ValueError(
            f"Invalid run_id '{run_id}'. Path separators and dots are rejected."
        )
    return run_id


@dataclass(frozen=True)
class SmokeConfig:
    """Configuration governing controlled smoke crawl execution.

    Safety boundaries:
    - live: strictly required for live network requests.
    - max_urls: default 50; values > 50 rejected unless allow_over_50 is True.
    - values <= 0 or non-integer rejected.
    """

    db_path: Path
    storage_root: Path
    run_id: str
    seeds: tuple[str, ...]
    live: bool = False
    max_urls: int = 50
    allow_over_50: bool = False
    reports_dir: Path | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.live, bool):
            raise ValueError("live must be a boolean.")

        if isinstance(self.max_urls, bool) or not isinstance(self.max_urls, int):
            raise ValueError("max_urls must be an integer.")

        if self.max_urls <= 0:
            raise ValueError(f"max_urls must be positive, got {self.max_urls}.")

        if self.max_urls > 50 and not self.allow_over_50:
            raise ValueError(
                f"max_urls ({self.max_urls}) exceeds safety default of 50. "
                "Explicit opt-in (--allow-over-50) is required."
            )

        if not self.seeds:
            raise ValueError("At least one seed URL is required.")

        for seed in self.seeds:
            if not isinstance(seed, str) or not seed.strip():
                raise ValueError("Seed URLs must be non-empty strings.")

        validate_smoke_run_id(self.run_id)


@dataclass(frozen=True)
class SmokeRunSummary:
    """Telemetry and outcome summary for a smoke crawl run."""

    run_id: str
    content_fetch_attempts: int
    successful_snapshots: int
    registered_urls: int
    queued_remaining: int
    fetched_count: int
    failed_retryable_count: int
    failed_terminal_count: int
    review_required_count: int
    excluded_count: int
    template_junk_count: int
    documents_count: int
    external_count: int
    reports_written: Path | None = None
    stop_reason: str = ""


__all__ = [
    "RUN_ID_PATTERN",
    "SmokeConfig",
    "SmokeRunSummary",
    "validate_smoke_run_id",
]

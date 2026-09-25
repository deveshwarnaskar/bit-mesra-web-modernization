"""Immutable record models for persisted link-graph evidence (CRAWL-012)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LinkRecord:
    """One persisted source-to-destination anchor observation."""

    id: int
    source_url_id: int
    destination_raw: str
    destination_url_id: int | None
    anchor_text: str | None
    rel: tuple[str, ...]
    target: str | None
    is_internal: bool
    discovered_at: str


__all__ = ["LinkRecord"]

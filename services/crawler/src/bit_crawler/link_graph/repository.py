"""SQLite persistence for extracted source-to-destination link evidence (CRAWL-012).

The repository is deliberately persistence-only. It accepts an existing
sqlite3.Connection and never normalizes, classifies, schedules, fetches, or
registers destination URLs.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Any

from bit_crawler.link_graph.errors import (
    LinkGraphNotFoundError,
    LinkGraphValidationError,
)
from bit_crawler.link_graph.models import LinkRecord
from bit_crawler.links import ExtractedLink
from bit_crawler.registry.validation import canonical_utc_iso

LinkRow = tuple[
    int,
    int,
    str,
    int | None,
    str | None,
    str,
    str | None,
    int,
    str,
]


def _validate_positive_int(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise LinkGraphValidationError(f"{field} must be a positive integer")
    return value


def _serialize_rel(rel: object) -> str:
    if not isinstance(rel, tuple):
        raise LinkGraphValidationError("rel must be a tuple of strings")
    tokens: list[str] = []
    for token in rel:
        if not isinstance(token, str) or not token:
            raise LinkGraphValidationError("rel tokens must be non-empty strings")
        tokens.append(token)
    return json.dumps(tokens, ensure_ascii=False, separators=(",", ":"))


def _deserialize_rel(text: str | None) -> tuple[str, ...]:
    if text is None:
        return ()
    try:
        value: Any = json.loads(text)
    except (TypeError, json.JSONDecodeError) as exc:
        raise LinkGraphValidationError("stored rel is not valid JSON") from exc
    if not isinstance(value, list) or any(
        not isinstance(token, str) or not token for token in value
    ):
        raise LinkGraphValidationError(
            "stored rel must be a JSON array of non-empty strings"
        )
    return tuple(value)


def _build_link_record(row: LinkRow) -> LinkRecord:
    (
        id_,
        source_url_id,
        destination_raw,
        destination_url_id,
        anchor_text,
        rel_text,
        target,
        is_internal,
        discovered_at,
    ) = row
    return LinkRecord(
        id=id_,
        source_url_id=source_url_id,
        destination_raw=destination_raw,
        destination_url_id=destination_url_id,
        anchor_text=anchor_text,
        rel=_deserialize_rel(rel_text),
        target=target,
        is_internal=bool(is_internal),
        discovered_at=discovered_at,
    )


class LinkGraphRepository:
    """Typed access to link observations using a caller-owned connection."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def _require_url(self, url_id: int, field: str) -> None:
        validated = _validate_positive_int(url_id, field)
        row = self._connection.execute(
            "SELECT 1 FROM urls WHERE id = ?",
            (validated,),
        ).fetchone()
        if row is None:
            raise LinkGraphNotFoundError(f"{field} URL not found: {validated}")

    def record_link(
        self,
        source_url_id: int,
        link: ExtractedLink | None = None,
        *,
        destination_raw: str | None = None,
        destination_url_id: int | None = None,
        anchor_text: str | None = None,
        rel: tuple[str, ...] | None = None,
        target: str | None = None,
        is_internal: bool,
        discovered_at: datetime,
    ) -> LinkRecord:
        """Persist one extracted anchor observation without deduplication."""
        self._require_url(source_url_id, "source_url_id")
        if destination_url_id is not None:
            self._require_url(destination_url_id, "destination_url_id")

        if link is not None:
            if not isinstance(link, ExtractedLink):
                raise LinkGraphValidationError("link must be an ExtractedLink")
            raw_href = link.raw_href
            anchor = link.anchor_text
            rel_tokens = link.rel
            target_val = link.target
            if destination_raw is not None and destination_raw != raw_href:
                raise LinkGraphValidationError(
                    "destination_raw must match link.raw_href when both are provided"
                )
        else:
            if destination_raw is None:
                raise LinkGraphValidationError(
                    "either link or destination_raw must be provided"
                )
            raw_href = destination_raw
            anchor = anchor_text
            rel_tokens = rel if rel is not None else ()
            target_val = target

        if not isinstance(raw_href, str):
            raise LinkGraphValidationError("destination_raw must be a string")
        if anchor is not None and not isinstance(anchor, str):
            raise LinkGraphValidationError("anchor_text must be a string or None")
        if target_val is not None and not isinstance(target_val, str):
            raise LinkGraphValidationError("target must be a string or None")
        if not isinstance(is_internal, bool):
            raise LinkGraphValidationError("is_internal must be a bool")
        if not isinstance(discovered_at, datetime):
            raise LinkGraphValidationError("discovered_at must be a datetime")

        try:
            discovered_at_text = canonical_utc_iso(discovered_at)
        except Exception as exc:
            raise LinkGraphValidationError(str(exc)) from exc

        rel_text = _serialize_rel(rel_tokens)
        cursor = self._connection.execute(
            "INSERT INTO links ("
            "source_url_id, destination_raw, destination_url_id, anchor_text, "
            "rel, target, is_internal, discovered_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                source_url_id,
                raw_href,
                destination_url_id,
                anchor,
                rel_text,
                target_val,
                int(is_internal),
                discovered_at_text,
            ),
        )
        link_id = cursor.lastrowid
        if link_id is None:
            raise LinkGraphValidationError("link insert did not return an id")
        return self.get_link(int(link_id))

    def get_link(self, link_id: int) -> LinkRecord:
        """Fetch a persisted link by positive integer id."""
        validated = _validate_positive_int(link_id, "link_id")
        row = self._connection.execute(
            "SELECT id, source_url_id, destination_raw, destination_url_id, "
            "anchor_text, rel, target, is_internal, discovered_at "
            "FROM links WHERE id = ?",
            (validated,),
        ).fetchone()
        if row is None:
            raise LinkGraphNotFoundError(f"link not found: {validated}")
        return _build_link_record(row)

    def list_links_for_source(self, source_url_id: int) -> list[LinkRecord]:
        """List source observations in stable insertion/id order."""
        self._require_url(source_url_id, "source_url_id")
        rows = self._connection.execute(
            "SELECT id, source_url_id, destination_raw, destination_url_id, "
            "anchor_text, rel, target, is_internal, discovered_at "
            "FROM links WHERE source_url_id = ? ORDER BY id ASC",
            (source_url_id,),
        ).fetchall()
        return [_build_link_record(row) for row in rows]


__all__ = ["LinkGraphRepository"]

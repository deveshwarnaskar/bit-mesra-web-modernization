"""SQLite repository for the URL registry (CRAWL-003).

The repository operates on an EXISTING ``sqlite3.Connection`` supplied by the
caller. It never creates global connections and never owns or closes a caller's
connection; connection lifecycle stays with the database helpers in
``bit_crawler.db``.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from bit_crawler.registry.enums import (
    CrawlRunStatus,
    CrawlState,
    DiscoverySourceType,
    UrlClassification,
)
from bit_crawler.registry.models import CrawlRun, DiscoveryRecord, UrlRecord
from bit_crawler.registry.validation import (
    RegistryNotFoundError,
    RegistryValidationError,
    canonical_utc_iso,
    parse_utc_iso,
    resolve_timestamp,
    serialize_config_deterministic,
    struct_validate_url_parts,
)

UrlRow = tuple[
    int,
    str,
    str,
    str,
    str,
    str,
    str,
    str,
    str,
    int | None,
    str | None,
    str | None,
    str | None,
    str,
    str,
    str | None,
    int,
    str | None,
    str | None,
]
DiscoveryRow = tuple[int, int, int | None, str, str, int | None, str, str]


def _build_url_record(row: UrlRow) -> UrlRecord:
    (
        id_,
        raw_url,
        normalized_url,
        scheme,
        host,
        path,
        query,
        classification,
        crawl_state,
        http_status,
        content_type,
        final_url,
        content_hash,
        first_seen_at,
        last_seen_at,
        fetched_at,
        fetch_count,
        error_code,
        error_detail,
    ) = row
    return UrlRecord(
        id=id_,
        raw_url=raw_url,
        normalized_url=normalized_url,
        scheme=scheme,
        host=host,
        path=path,
        query=query,
        classification=UrlClassification(classification),
        crawl_state=CrawlState(crawl_state),
        http_status=http_status,
        content_type=content_type,
        final_url=final_url,
        content_hash=content_hash,
        first_seen_at=first_seen_at,
        last_seen_at=last_seen_at,
        fetched_at=fetched_at,
        fetch_count=fetch_count,
        error_code=error_code,
        error_detail=error_detail,
    )


def _build_discovery_record(row: DiscoveryRow) -> DiscoveryRecord:
    (
        id_,
        url_id,
        crawl_run_id,
        source_type,
        source_ref,
        parent_url_id,
        discovered_raw_url,
        discovered_at,
    ) = row
    return DiscoveryRecord(
        id=id_,
        url_id=url_id,
        source_type=DiscoverySourceType(source_type),
        discovered_raw_url=discovered_raw_url,
        discovered_at=discovered_at,
        crawl_run_id=crawl_run_id,
        source_ref=source_ref,
        parent_url_id=parent_url_id,
    )


class RegistryRepository:
    """Typed access to ``crawl_runs``, ``urls``, and ``discoveries``.

    Accepts an existing connection provided by the caller (for example from
    ``managed_connection``). Converts user-facing validation and not-found
    cases into explicit :class:`RegistryError` subclasses while leaving raw
    ``sqlite3.IntegrityError`` visible for programming/schema bugs.
    """

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    # ------------------------------------------------------------------
    # Crawl runs
    # ------------------------------------------------------------------

    def create_crawl_run(
        self,
        config: Mapping[str, Any],
        *,
        notes: str | None = None,
        status: CrawlRunStatus = CrawlRunStatus.CREATED,
    ) -> CrawlRun:
        """Create a crawl run with deterministic canonical config JSON."""
        config_json = serialize_config_deterministic(config)
        created_at = resolve_timestamp(None)
        cursor = self._connection.execute(
            "INSERT INTO crawl_runs (created_at, status, config_json, notes) "
            "VALUES (?, ?, ?, ?)",
            (created_at, status.value, config_json, notes),
        )
        run_id = cursor.lastrowid
        if run_id is None:
            raise RegistryValidationError("crawl run insert did not return an id")
        return CrawlRun(
            id=int(run_id),
            created_at=created_at,
            status=status,
            config_json=config_json,
            started_at=None,
            finished_at=None,
            notes=notes,
        )

    def get_crawl_run(self, run_id: int) -> CrawlRun:
        """Fetch a crawl run by id."""
        row = self._connection.execute(
            "SELECT id, created_at, status, config_json, started_at, "
            "finished_at, notes FROM crawl_runs WHERE id = ?",
            (run_id,),
        ).fetchone()
        if row is None:
            raise RegistryNotFoundError(f"crawl run not found: {run_id}")
        (
            id_,
            created_at,
            status,
            config_json,
            started_at,
            finished_at,
            notes,
        ) = row
        return CrawlRun(
            id=id_,
            created_at=created_at,
            status=CrawlRunStatus(status),
            config_json=config_json,
            started_at=started_at,
            finished_at=finished_at,
            notes=notes,
        )

    # ------------------------------------------------------------------
    # URLs
    # ------------------------------------------------------------------

    def register_url(
        self,
        raw_url: str,
        normalized_url: str,
        *,
        classification: UrlClassification = UrlClassification.UNKNOWN,
        crawl_state: CrawlState = CrawlState.PENDING,
        seen_at: datetime | None = None,
    ) -> UrlRecord:
        """Register a normalized URL identity.

        ``normalized_url`` is the identity key; the caller has already selected
        it (normalization itself belongs to CRAWL-004). Re-registration returns
        the existing identity and never overwrites the original ``raw_url``.
        Time bounds are updated chronologically:
        ``first_seen_at = min(existing, incoming)`` and
        ``last_seen_at = max(existing, incoming)`` as real UTC instants.
        Classification and crawl state are preserved on duplicates; later
        tickets provide explicit update operations for those.

        ``seen_at`` must be a timezone-aware :class:`datetime`; naive values are
        rejected with :class:`RegistryValidationError`. Aware values are
        normalized to UTC and persisted as canonical ISO-8601 text.
        """
        parts = struct_validate_url_parts(raw_url, normalized_url)
        incoming = parse_utc_iso(resolve_timestamp(seen_at))

        existing = self.get_url_by_normalized_url_or_none(normalized_url)
        if existing is not None:
            existing_first = parse_utc_iso(existing.first_seen_at)
            existing_last = parse_utc_iso(existing.last_seen_at)
            first_seen = canonical_utc_iso(min(existing_first, incoming))
            last_seen = canonical_utc_iso(max(existing_last, incoming))
            needs_time_update = (
                first_seen != existing.first_seen_at
                or last_seen != existing.last_seen_at
            )
            if needs_time_update:
                self._connection.execute(
                    "UPDATE urls SET first_seen_at = ?, last_seen_at = ? WHERE id = ?",
                    (first_seen, last_seen, existing.id),
                )
            return self.get_url(existing.id)

        seen_at_text = canonical_utc_iso(incoming)
        cursor = self._connection.execute(
            "INSERT INTO urls ("
            "raw_url, normalized_url, scheme, host, path, query, "
            "classification, crawl_state, first_seen_at, last_seen_at"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                raw_url,
                normalized_url,
                parts.scheme,
                parts.host,
                parts.path,
                parts.query,
                classification.value,
                crawl_state.value,
                seen_at_text,
                seen_at_text,
            ),
        )
        url_id = cursor.lastrowid
        if url_id is None:
            raise RegistryValidationError("url insert did not return an id")
        return self.get_url(int(url_id))

    def get_url(self, url_id: int) -> UrlRecord:
        """Fetch a URL by integer id."""
        existing = self.get_url_or_none(url_id)
        if existing is None:
            raise RegistryNotFoundError(f"url not found: {url_id}")
        return existing

    def get_url_by_normalized_url(self, normalized_url: str) -> UrlRecord:
        """Fetch a URL by its normalized identity key."""
        existing = self.get_url_by_normalized_url_or_none(normalized_url)
        if existing is None:
            raise RegistryNotFoundError(
                f"url not found for normalized_url: {normalized_url}"
            )
        return existing

    def get_url_or_none(self, url_id: int) -> UrlRecord | None:
        """Fetch a URL by id, returning ``None`` when absent."""
        row = self._connection.execute(
            "SELECT id, raw_url, normalized_url, scheme, host, path, query, "
            "classification, crawl_state, http_status, content_type, final_url, "
            "content_hash, first_seen_at, last_seen_at, fetched_at, fetch_count, "
            "error_code, error_detail FROM urls WHERE id = ?",
            (url_id,),
        ).fetchone()
        return _build_url_record(row) if row is not None else None

    def get_url_by_normalized_url_or_none(
        self, normalized_url: str
    ) -> UrlRecord | None:
        """Fetch a URL by normalized identity, returning ``None`` when absent."""
        row = self._connection.execute(
            "SELECT id, raw_url, normalized_url, scheme, host, path, query, "
            "classification, crawl_state, http_status, content_type, final_url, "
            "content_hash, first_seen_at, last_seen_at, fetched_at, fetch_count, "
            "error_code, error_detail FROM urls WHERE normalized_url = ?",
            (normalized_url,),
        ).fetchone()
        return _build_url_record(row) if row is not None else None

    # ------------------------------------------------------------------
    # Discoveries
    # ------------------------------------------------------------------

    def record_discovery(
        self,
        url_id: int,
        source_type: DiscoverySourceType,
        discovered_raw_url: str,
        *,
        crawl_run_id: int | None = None,
        source_ref: str = "",
        parent_url_id: int | None = None,
        discovered_at: datetime | None = None,
    ) -> DiscoveryRecord:
        """Record one discovery observation event.

        An exact duplicate discovery (same identity dimensions) returns the
        existing record and inserts nothing; the original ``discovered_at`` is
        preserved. Different source types, parent URLs, raw spellings, and
        crawl runs remain separate.

        ``discovered_at`` must be a timezone-aware :class:`datetime`; naive
        values are rejected with :class:`RegistryValidationError`. Aware values
        are normalized to UTC and persisted as canonical ISO-8601 text.
        """
        discovered_at_text = resolve_timestamp(discovered_at)
        identity_columns = (
            "url_id",
            "COALESCE(crawl_run_id, 0)",
            "source_type",
            "source_ref",
            "COALESCE(parent_url_id, 0)",
            "discovered_raw_url",
        )
        existing = self._connection.execute(
            "SELECT id, url_id, crawl_run_id, source_type, source_ref, "
            "parent_url_id, discovered_raw_url, discovered_at "
            "FROM discoveries WHERE "
            + " AND ".join([f"{column} = ?" for column in identity_columns]),
            (
                url_id,
                crawl_run_id if crawl_run_id is not None else 0,
                source_type.value,
                source_ref,
                parent_url_id if parent_url_id is not None else 0,
                discovered_raw_url,
            ),
        ).fetchone()
        if existing is not None:
            return _build_discovery_record(existing)

        cursor = self._connection.execute(
            "INSERT INTO discoveries (url_id, crawl_run_id, source_type, "
            "source_ref, parent_url_id, discovered_raw_url, discovered_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                url_id,
                crawl_run_id,
                source_type.value,
                source_ref,
                parent_url_id,
                discovered_raw_url,
                discovered_at_text,
            ),
        )
        discovery_id = cursor.lastrowid
        if discovery_id is None:
            raise RegistryValidationError("discovery insert did not return an id")
        return self.get_discovery(int(discovery_id))

    def get_discovery(self, discovery_id: int) -> DiscoveryRecord:
        """Fetch a discovery record by id."""
        row = self._connection.execute(
            "SELECT id, url_id, crawl_run_id, source_type, source_ref, "
            "parent_url_id, discovered_raw_url, discovered_at "
            "FROM discoveries WHERE id = ?",
            (discovery_id,),
        ).fetchone()
        if row is None:
            raise RegistryNotFoundError(f"discovery not found: {discovery_id}")
        return _build_discovery_record(row)

    def list_discoveries_for_url(self, url_id: int) -> list[DiscoveryRecord]:
        """List all discovery events for a URL in deterministic order."""
        rows = self._connection.execute(
            "SELECT id, url_id, crawl_run_id, source_type, source_ref, "
            "parent_url_id, discovered_raw_url, discovered_at "
            "FROM discoveries WHERE url_id = ? "
            "ORDER BY discovered_at ASC, id ASC",
            (url_id,),
        ).fetchall()
        return [_build_discovery_record(row) for row in rows]


__all__ = ["RegistryRepository"]

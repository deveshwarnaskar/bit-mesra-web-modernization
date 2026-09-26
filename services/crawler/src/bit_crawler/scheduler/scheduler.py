"""Deterministic SQLite-backed scheduler and state machine (CRAWL-013).

Manages URL lifecycle transitions with crash recovery and atomic claim semantics.
Pure persistence operations on caller-owned sqlite3.Connection.
Zero network access, zero URL classification, and zero link extraction.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from bit_crawler.registry.enums import CrawlState, UrlClassification
from bit_crawler.registry.models import UrlRecord
from bit_crawler.registry.validation import (
    RegistryValidationError,
    canonical_utc_iso,
)
from bit_crawler.scheduler.errors import (
    InvalidStateTransitionError,
    SchedulerNotFoundError,
    SchedulerValidationError,
)

URL_COLUMNS = (
    "id, raw_url, normalized_url, scheme, host, path, query, classification, "
    "crawl_state, http_status, content_type, final_url, content_hash, "
    "first_seen_at, last_seen_at, fetched_at, fetch_count, error_code, error_detail"
)

MAX_SCHEDULER_FETCH_CLAIMS: int = 3

ALLOWED_TRANSITIONS: dict[CrawlState, frozenset[CrawlState]] = {
    CrawlState.PENDING: frozenset({CrawlState.QUEUED}),
    CrawlState.FAILED_RETRYABLE: frozenset(
        {CrawlState.QUEUED, CrawlState.REVIEW_REQUIRED}
    ),
    CrawlState.QUEUED: frozenset({CrawlState.FETCHING}),
    CrawlState.FETCHING: frozenset(
        {
            CrawlState.FETCHED,
            CrawlState.FAILED_RETRYABLE,
            CrawlState.FAILED_TERMINAL,
            CrawlState.REVIEW_REQUIRED,
            CrawlState.EXCLUDED,
        }
    ),
    CrawlState.FETCHED: frozenset(),
    CrawlState.FAILED_TERMINAL: frozenset(),
    CrawlState.REVIEW_REQUIRED: frozenset(),
    CrawlState.EXCLUDED: frozenset(),
}


def _validate_positive_int(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise SchedulerValidationError(f"{field} must be a positive integer")
    return value


def _build_url_record(row: tuple[Any, ...]) -> UrlRecord:
    return UrlRecord(
        id=row[0],
        raw_url=row[1],
        normalized_url=row[2],
        scheme=row[3],
        host=row[4],
        path=row[5],
        query=row[6],
        classification=UrlClassification(row[7]),
        crawl_state=CrawlState(row[8]),
        http_status=row[9],
        content_type=row[10],
        final_url=row[11],
        content_hash=row[12],
        first_seen_at=row[13],
        last_seen_at=row[14],
        fetched_at=row[15],
        fetch_count=row[16],
        error_code=row[17],
        error_detail=row[18],
    )


class CrawlScheduler:
    """Deterministic scheduler for URL crawl state transitions."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def get_url(self, url_id: int) -> UrlRecord:
        """Fetch a URL record by positive integer id."""
        validated_id = _validate_positive_int(url_id, "url_id")
        row = self._connection.execute(
            f"SELECT {URL_COLUMNS} FROM urls WHERE id = ?",
            (validated_id,),
        ).fetchone()
        if row is None:
            raise SchedulerNotFoundError(f"URL not found with id: {validated_id}")
        return _build_url_record(row)

    def _queue_by_states(
        self,
        states: tuple[str, ...],
        limit: int | None = None,
    ) -> tuple[UrlRecord, ...]:
        if limit is not None:
            if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
                raise SchedulerValidationError(
                    "limit must be a positive integer or None"
                )

        state_placeholders = ",".join("?" for _ in states)
        cursor = self._connection.cursor()
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            query = (
                f"SELECT id FROM urls WHERE crawl_state IN ({state_placeholders}) "
                "ORDER BY id ASC"
            )
            params: list[Any] = list(states)
            if limit is not None:
                query += " LIMIT ?"
                params.append(limit)

            rows = cursor.execute(query, params).fetchall()
            if not rows:
                self._connection.execute("COMMIT")
                return ()

            ids = [row[0] for row in rows]
            id_placeholders = ",".join("?" for _ in ids)
            cursor.execute(
                "UPDATE urls SET crawl_state = 'queued' "
                f"WHERE id IN ({id_placeholders})",
                ids,
            )
            updated_rows = cursor.execute(
                f"SELECT {URL_COLUMNS} FROM urls "
                f"WHERE id IN ({id_placeholders}) ORDER BY id ASC",
                ids,
            ).fetchall()
            self._connection.execute("COMMIT")
            return tuple(_build_url_record(row) for row in updated_rows)
        except Exception:
            self._connection.execute("ROLLBACK")
            raise

    def queue_ready(self, limit: int | None = None) -> tuple[UrlRecord, ...]:
        """Transition eligible PENDING and FAILED_RETRYABLE URLs to QUEUED.

        Selects URLs in ascending id order. If limit is provided, queues at most
        limit URLs.
        """
        return self._queue_by_states(("pending", "failed_retryable"), limit=limit)

    def queue_pending(self, limit: int | None = None) -> tuple[UrlRecord, ...]:
        """Transition only PENDING URLs to QUEUED in ascending id order.

        This is used after an invocation has started so retryable URLs created
        during that invocation remain durable for the next invocation instead
        of being immediately retried.
        """
        return self._queue_by_states(("pending",), limit=limit)

    def claim_next(self) -> UrlRecord | None:
        """Atomically claim the lowest-id QUEUED URL and transition it to FETCHING.

        Increments fetch_count exactly once. Returns None if the queue is empty.
        """
        cursor = self._connection.cursor()
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            row = cursor.execute(
                "SELECT id FROM urls WHERE crawl_state = 'queued' "
                "ORDER BY id ASC LIMIT 1"
            ).fetchone()
            if row is None:
                self._connection.execute("COMMIT")
                return None
            url_id = row[0]
            cursor.execute(
                "UPDATE urls SET crawl_state = 'fetching', "
                "fetch_count = fetch_count + 1 WHERE id = ?",
                (url_id,),
            )
            updated_row = cursor.execute(
                f"SELECT {URL_COLUMNS} FROM urls WHERE id = ?",
                (url_id,),
            ).fetchone()
            self._connection.execute("COMMIT")
            return _build_url_record(updated_row)
        except Exception:
            self._connection.execute("ROLLBACK")
            raise

    def recover_interrupted(self) -> tuple[UrlRecord, ...]:
        """Recover interrupted FETCHING URLs by transitioning them to FAILED_RETRYABLE.

        Does not alter fetch_count. Returns recovered UrlRecords in ascending id order.
        Idempotent on repeated calls.
        """
        cursor = self._connection.cursor()
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            rows = cursor.execute(
                "SELECT id FROM urls WHERE crawl_state = 'fetching' ORDER BY id ASC"
            ).fetchall()
            if not rows:
                self._connection.execute("COMMIT")
                return ()
            ids = [r[0] for r in rows]
            placeholders = ",".join("?" for _ in ids)
            cursor.execute(
                "UPDATE urls SET crawl_state = 'failed_retryable' "
                f"WHERE id IN ({placeholders})",
                ids,
            )
            updated_rows = cursor.execute(
                f"SELECT {URL_COLUMNS} FROM urls WHERE id IN ({placeholders}) "
                "ORDER BY id ASC",
                ids,
            ).fetchall()
            self._connection.execute("COMMIT")
            return tuple(_build_url_record(r) for r in updated_rows)
        except Exception:
            self._connection.execute("ROLLBACK")
            raise

    def exhaust_retryable(
        self,
        max_fetch_claims: int = MAX_SCHEDULER_FETCH_CLAIMS,
    ) -> tuple[UrlRecord, ...]:
        """Transition FAILED_RETRYABLE URLs at or over claim budget to REVIEW_REQUIRED.

        Does not alter fetch_count or HTTP outcome attributes. Returns transitioned
        UrlRecords in ascending id order. Idempotent on repeated calls.
        """
        validated_budget = _validate_positive_int(max_fetch_claims, "max_fetch_claims")
        cursor = self._connection.cursor()
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            rows = cursor.execute(
                "SELECT id, fetch_count, error_code, error_detail FROM urls "
                "WHERE crawl_state = 'failed_retryable' AND fetch_count >= ? "
                "ORDER BY id ASC",
                (validated_budget,),
            ).fetchall()
            if not rows:
                self._connection.execute("COMMIT")
                return ()

            for r in rows:
                url_id, fetch_count, old_error_code, old_error_detail = r
                last_code = old_error_code if old_error_code is not None else "none"
                last_detail = (
                    old_error_detail if old_error_detail is not None else "none"
                )
                detail = (
                    f"Retry budget exhausted after {fetch_count} scheduler claims "
                    f"(budget={validated_budget}); last_error={last_code}; "
                    f"last_detail={last_detail}"
                )
                cursor.execute(
                    "UPDATE urls SET crawl_state = 'review_required', "
                    "error_code = ?, error_detail = ? WHERE id = ?",
                    ("retry_exhausted", detail, url_id),
                )

            ids = [r[0] for r in rows]
            placeholders = ",".join("?" for _ in ids)
            updated_rows = cursor.execute(
                f"SELECT {URL_COLUMNS} FROM urls WHERE id IN ({placeholders}) "
                "ORDER BY id ASC",
                ids,
            ).fetchall()
            self._connection.execute("COMMIT")
            return tuple(_build_url_record(r) for r in updated_rows)
        except Exception:
            self._connection.execute("ROLLBACK")
            raise

    def _transition(
        self,
        url_id: int,
        target_state: CrawlState,
        *,
        fetched_at: str | None = None,
        error_code: str | None = None,
        error_detail: str | None = None,
        clear_errors: bool = False,
        increment_fetch_count: bool = False,
    ) -> UrlRecord:
        validated_id = _validate_positive_int(url_id, "url_id")
        cursor = self._connection.cursor()
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            row = cursor.execute(
                f"SELECT {URL_COLUMNS} FROM urls WHERE id = ?",
                (validated_id,),
            ).fetchone()
            if row is None:
                raise SchedulerNotFoundError(f"URL not found with id: {validated_id}")

            current_state = CrawlState(row[8])
            allowed = ALLOWED_TRANSITIONS.get(current_state, frozenset())
            if target_state not in allowed:
                raise InvalidStateTransitionError(
                    f"Illegal state transition from '{current_state.value}' "
                    f"to '{target_state.value}' for URL id {validated_id}"
                )

            updates = ["crawl_state = ?"]
            params: list[Any] = [target_state.value]

            if increment_fetch_count:
                updates.append("fetch_count = fetch_count + 1")

            if fetched_at is not None:
                updates.append("fetched_at = ?")
                params.append(fetched_at)

            if clear_errors:
                updates.append("error_code = NULL")
                updates.append("error_detail = NULL")
            else:
                if error_code is not None:
                    updates.append("error_code = ?")
                    params.append(error_code)
                if error_detail is not None:
                    updates.append("error_detail = ?")
                    params.append(error_detail)

            params.append(validated_id)
            set_clause = ", ".join(updates)
            cursor.execute(f"UPDATE urls SET {set_clause} WHERE id = ?", params)

            updated_row = cursor.execute(
                f"SELECT {URL_COLUMNS} FROM urls WHERE id = ?",
                (validated_id,),
            ).fetchone()
            self._connection.execute("COMMIT")
            return _build_url_record(updated_row)
        except Exception:
            self._connection.execute("ROLLBACK")
            raise

    def transition(
        self,
        url_id: int,
        target_state: CrawlState,
        *,
        fetched_at: datetime | None = None,
        error_code: str | None = None,
        error_detail: str | None = None,
    ) -> UrlRecord:
        """Transition a URL to target_state enforcing state machine rules."""
        if not isinstance(target_state, CrawlState):
            raise SchedulerValidationError(
                "target_state must be a CrawlState enum, "
                f"got {type(target_state).__name__}"
            )

        canonical_timestamp = None
        clear_errors = False

        if target_state == CrawlState.FETCHED:
            if fetched_at is None:
                raise SchedulerValidationError(
                    "fetched_at is required when transitioning to FETCHED"
                )
            if not isinstance(fetched_at, datetime):
                raise SchedulerValidationError("fetched_at must be a datetime")
            try:
                canonical_timestamp = canonical_utc_iso(fetched_at)
            except RegistryValidationError as exc:
                raise SchedulerValidationError(str(exc)) from exc
            clear_errors = True
        elif fetched_at is not None:
            raise SchedulerValidationError(
                "fetched_at may only be specified when transitioning to FETCHED"
            )

        if error_code is not None and not isinstance(error_code, str):
            raise SchedulerValidationError("error_code must be a string or None")
        if error_detail is not None and not isinstance(error_detail, str):
            raise SchedulerValidationError("error_detail must be a string or None")

        increment_fetch_count = target_state == CrawlState.FETCHING
        return self._transition(
            url_id,
            target_state,
            fetched_at=canonical_timestamp,
            error_code=error_code,
            error_detail=error_detail,
            clear_errors=clear_errors,
            increment_fetch_count=increment_fetch_count,
        )

    def mark_fetched(self, url_id: int, *, fetched_at: datetime) -> UrlRecord:
        """Mark a FETCHING URL as FETCHED with canonical timestamp."""
        return self.transition(url_id, CrawlState.FETCHED, fetched_at=fetched_at)

    def mark_retryable(
        self,
        url_id: int,
        *,
        error_code: str | None = None,
        error_detail: str | None = None,
    ) -> UrlRecord:
        """Mark a FETCHING URL as FAILED_RETRYABLE."""
        return self.transition(
            url_id,
            CrawlState.FAILED_RETRYABLE,
            error_code=error_code,
            error_detail=error_detail,
        )

    def mark_failed_terminal(
        self,
        url_id: int,
        *,
        error_code: str | None = None,
        error_detail: str | None = None,
    ) -> UrlRecord:
        """Mark a FETCHING URL as FAILED_TERMINAL."""
        return self.transition(
            url_id,
            CrawlState.FAILED_TERMINAL,
            error_code=error_code,
            error_detail=error_detail,
        )

    def mark_review_required(
        self,
        url_id: int,
        *,
        error_code: str | None = None,
        error_detail: str | None = None,
    ) -> UrlRecord:
        """Mark a FETCHING URL as REVIEW_REQUIRED."""
        return self.transition(
            url_id,
            CrawlState.REVIEW_REQUIRED,
            error_code=error_code,
            error_detail=error_detail,
        )

    def mark_excluded(
        self,
        url_id: int,
        *,
        error_code: str | None = None,
        error_detail: str | None = None,
    ) -> UrlRecord:
        """Mark a FETCHING URL as EXCLUDED."""
        return self.transition(
            url_id,
            CrawlState.EXCLUDED,
            error_code=error_code,
            error_detail=error_detail,
        )


__all__ = [
    "ALLOWED_TRANSITIONS",
    "CrawlScheduler",
    "MAX_SCHEDULER_FETCH_CLAIMS",
]

"""Tests for deterministic crawler scheduler and state machine (CRAWL-013)."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from bit_crawler.db import connect_database, migrate
from bit_crawler.registry.enums import CrawlState
from bit_crawler.scheduler import (
    CrawlScheduler,
    InvalidStateTransitionError,
    SchedulerNotFoundError,
    SchedulerValidationError,
)

FIXED_TIME = datetime(2026, 9, 26, 12, 0, tzinfo=UTC)


@pytest.fixture
def db_conn(tmp_path: Path) -> tuple[sqlite3.Connection, Path]:
    database = tmp_path / "scheduler.db"
    migrate(database)
    conn = connect_database(database)
    try:
        yield conn, database
    finally:
        conn.close()


def insert_url(
    conn: sqlite3.Connection,
    url: str,
    *,
    state: CrawlState = CrawlState.PENDING,
    fetch_count: int = 0,
    fetched_at: str | None = None,
    error_code: str | None = None,
    error_detail: str | None = None,
) -> int:
    cursor = conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, fetch_count, fetched_at, error_code, error_detail, "
        "first_seen_at, last_seen_at"
        ") VALUES (?, ?, 'https', 'bitmesra.ac.in', '/path', '', "
        "'page', ?, ?, ?, ?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
        (
            url,
            url,
            state.value,
            fetch_count,
            fetched_at,
            error_code,
            error_detail,
        ),
    )
    assert cursor.lastrowid is not None
    return int(cursor.lastrowid)


# 1. queue PENDING -> QUEUED
def test_queue_pending_to_queued(db_conn: tuple[sqlite3.Connection, Path]) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.PENDING)
    scheduler = CrawlScheduler(conn)

    queued = scheduler.queue_ready()
    assert len(queued) == 1
    assert queued[0].id == url_id
    assert queued[0].crawl_state == CrawlState.QUEUED

    refetched = scheduler.get_url(url_id)
    assert refetched.crawl_state == CrawlState.QUEUED


# 2. queue FAILED_RETRYABLE -> QUEUED
def test_queue_failed_retryable_to_queued(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn, "https://bitmesra.ac.in/p1", state=CrawlState.FAILED_RETRYABLE
    )
    scheduler = CrawlScheduler(conn)

    queued = scheduler.queue_ready()
    assert len(queued) == 1
    assert queued[0].id == url_id
    assert queued[0].crawl_state == CrawlState.QUEUED


# 3. queue ordering by URL id
def test_queue_ordering_by_id(db_conn: tuple[sqlite3.Connection, Path]) -> None:
    conn, _ = db_conn
    id1 = insert_url(conn, "https://bitmesra.ac.in/p1")
    id2 = insert_url(conn, "https://bitmesra.ac.in/p2")
    id3 = insert_url(conn, "https://bitmesra.ac.in/p3")
    scheduler = CrawlScheduler(conn)

    queued = scheduler.queue_ready()
    assert [u.id for u in queued] == [id1, id2, id3]


# 4. queue limit
def test_queue_limit(db_conn: tuple[sqlite3.Connection, Path]) -> None:
    conn, _ = db_conn
    id1 = insert_url(conn, "https://bitmesra.ac.in/p1")
    id2 = insert_url(conn, "https://bitmesra.ac.in/p2")
    insert_url(conn, "https://bitmesra.ac.in/p3")
    scheduler = CrawlScheduler(conn)

    queued = scheduler.queue_ready(limit=2)
    assert len(queued) == 2
    assert [u.id for u in queued] == [id1, id2]


# 5. invalid queue limits
@pytest.mark.parametrize("bad_limit", [0, -1, -10, True, False, "5", 2.5])
def test_invalid_queue_limits(
    db_conn: tuple[sqlite3.Connection, Path], bad_limit: object
) -> None:
    conn, _ = db_conn
    scheduler = CrawlScheduler(conn)
    with pytest.raises(SchedulerValidationError, match="limit"):
        scheduler.queue_ready(limit=bad_limit)  # type: ignore[arg-type]


# 6. second queue_ready no-op
def test_second_queue_ready_is_noop(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    insert_url(conn, "https://bitmesra.ac.in/p1")
    scheduler = CrawlScheduler(conn)

    first = scheduler.queue_ready()
    assert len(first) == 1

    second = scheduler.queue_ready()
    assert second == ()


# 7. claim QUEUED -> FETCHING
def test_claim_queued_to_fetching(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.QUEUED)
    scheduler = CrawlScheduler(conn)

    record = scheduler.claim_next()
    assert record is not None
    assert record.id == url_id
    assert record.crawl_state == CrawlState.FETCHING


# 8. claim increments fetch_count exactly once
def test_claim_increments_fetch_count_once(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn,
        "https://bitmesra.ac.in/p1",
        state=CrawlState.QUEUED,
        fetch_count=0,
    )
    scheduler = CrawlScheduler(conn)

    record = scheduler.claim_next()
    assert record is not None
    assert record.fetch_count == 1

    persisted = scheduler.get_url(url_id)
    assert persisted.fetch_count == 1


# 9. empty queue returns None
def test_empty_queue_returns_none(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    scheduler = CrawlScheduler(conn)
    assert scheduler.claim_next() is None


# 10. repeated claim does not return same FETCHING row
def test_repeated_claim_does_not_return_same_fetching(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.QUEUED)
    scheduler = CrawlScheduler(conn)

    first = scheduler.claim_next()
    assert first is not None
    assert first.crawl_state == CrawlState.FETCHING

    second = scheduler.claim_next()
    assert second is None


# 11. two independent scheduler connections cannot claim same URL
def test_two_connections_cannot_claim_same_url(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn1, db_path = db_conn
    id1 = insert_url(conn1, "https://bitmesra.ac.in/p1", state=CrawlState.QUEUED)
    id2 = insert_url(conn1, "https://bitmesra.ac.in/p2", state=CrawlState.QUEUED)

    conn2 = connect_database(db_path)
    try:
        scheduler1 = CrawlScheduler(conn1)
        scheduler2 = CrawlScheduler(conn2)

        claim1 = scheduler1.claim_next()
        assert claim1 is not None
        assert claim1.id == id1

        claim2 = scheduler2.claim_next()
        assert claim2 is not None
        assert claim2.id == id2

        assert scheduler1.claim_next() is None
        assert scheduler2.claim_next() is None
    finally:
        conn2.close()


# 12. FETCHING -> FETCHED
def test_mark_fetched(db_conn: tuple[sqlite3.Connection, Path]) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.FETCHING)
    scheduler = CrawlScheduler(conn)

    record = scheduler.mark_fetched(url_id, fetched_at=FIXED_TIME)
    assert record.crawl_state == CrawlState.FETCHED
    assert record.fetched_at == FIXED_TIME.isoformat()
    assert record.error_code is None
    assert record.error_detail is None


# 13. fetched_at canonical UTC
def test_fetched_at_canonical_utc(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.FETCHING)
    scheduler = CrawlScheduler(conn)

    ist = timezone(timedelta(hours=5, minutes=30))
    time_ist = datetime(2026, 9, 26, 17, 30, tzinfo=ist)
    record = scheduler.mark_fetched(url_id, fetched_at=time_ist)
    assert record.fetched_at == "2026-09-26T12:00:00+00:00"


# 14. naive fetched_at rejected
def test_naive_fetched_at_rejected(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.FETCHING)
    scheduler = CrawlScheduler(conn)

    naive = datetime(2026, 9, 26, 12, 0)
    with pytest.raises(SchedulerValidationError, match="timezone-aware"):
        scheduler.mark_fetched(url_id, fetched_at=naive)


# 15. FETCHING -> FAILED_RETRYABLE
def test_mark_retryable(db_conn: tuple[sqlite3.Connection, Path]) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.FETCHING)
    scheduler = CrawlScheduler(conn)

    record = scheduler.mark_retryable(
        url_id, error_code="TIMEOUT", error_detail="Read timed out"
    )
    assert record.crawl_state == CrawlState.FAILED_RETRYABLE
    assert record.error_code == "TIMEOUT"
    assert record.error_detail == "Read timed out"


# 16. FETCHING -> FAILED_TERMINAL
def test_mark_failed_terminal(db_conn: tuple[sqlite3.Connection, Path]) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.FETCHING)
    scheduler = CrawlScheduler(conn)

    record = scheduler.mark_failed_terminal(
        url_id, error_code="HTTP_404", error_detail="Not Found"
    )
    assert record.crawl_state == CrawlState.FAILED_TERMINAL
    assert record.error_code == "HTTP_404"
    assert record.error_detail == "Not Found"


# 17. FETCHING -> REVIEW_REQUIRED
def test_mark_review_required(db_conn: tuple[sqlite3.Connection, Path]) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.FETCHING)
    scheduler = CrawlScheduler(conn)

    record = scheduler.mark_review_required(
        url_id, error_code="ROBOTS_REVIEW", error_detail="Needs robots review"
    )
    assert record.crawl_state == CrawlState.REVIEW_REQUIRED
    assert record.error_code == "ROBOTS_REVIEW"


# 18. FETCHING -> EXCLUDED
def test_mark_excluded(db_conn: tuple[sqlite3.Connection, Path]) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.FETCHING)
    scheduler = CrawlScheduler(conn)

    record = scheduler.mark_excluded(
        url_id, error_code="OUT_OF_SCOPE", error_detail="Subdomain disallowed"
    )
    assert record.crawl_state == CrawlState.EXCLUDED
    assert record.error_code == "OUT_OF_SCOPE"


# 19. optional error_code/error_detail persistence
def test_error_fields_optional(db_conn: tuple[sqlite3.Connection, Path]) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.FETCHING)
    scheduler = CrawlScheduler(conn)

    record = scheduler.mark_retryable(url_id)
    assert record.crawl_state == CrawlState.FAILED_RETRYABLE
    assert record.error_code is None
    assert record.error_detail is None


# 20. illegal PENDING -> FETCHING rejected
def test_illegal_pending_to_fetching_rejected(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.PENDING)
    scheduler = CrawlScheduler(conn)

    with pytest.raises(InvalidStateTransitionError, match="Illegal state transition"):
        scheduler.transition(url_id, CrawlState.FETCHING)


# 21. illegal QUEUED -> FETCHED rejected
def test_illegal_queued_to_fetched_rejected(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.QUEUED)
    scheduler = CrawlScheduler(conn)

    with pytest.raises(InvalidStateTransitionError, match="Illegal state transition"):
        scheduler.mark_fetched(url_id, fetched_at=FIXED_TIME)


# 22. FETCHED cannot transition/requeue
def test_fetched_cannot_transition_or_requeue(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn,
        "https://bitmesra.ac.in/p1",
        state=CrawlState.FETCHED,
        fetched_at="2026-01-01T00:00:00Z",
    )
    scheduler = CrawlScheduler(conn)

    # Cannot transition to any state
    for target in [
        CrawlState.PENDING,
        CrawlState.QUEUED,
        CrawlState.FETCHING,
        CrawlState.FAILED_RETRYABLE,
        CrawlState.FAILED_TERMINAL,
    ]:
        with pytest.raises(InvalidStateTransitionError):
            scheduler.transition(url_id, target)

    # Cannot be queued by queue_ready
    queued = scheduler.queue_ready()
    assert queued == ()


# 23. FAILED_TERMINAL cannot requeue
def test_failed_terminal_cannot_requeue(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn, "https://bitmesra.ac.in/p1", state=CrawlState.FAILED_TERMINAL
    )
    scheduler = CrawlScheduler(conn)

    with pytest.raises(InvalidStateTransitionError):
        scheduler.transition(url_id, CrawlState.QUEUED)
    assert scheduler.queue_ready() == ()


# 24. REVIEW_REQUIRED cannot requeue
def test_review_required_cannot_requeue(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn, "https://bitmesra.ac.in/p1", state=CrawlState.REVIEW_REQUIRED
    )
    scheduler = CrawlScheduler(conn)

    with pytest.raises(InvalidStateTransitionError):
        scheduler.transition(url_id, CrawlState.QUEUED)
    assert scheduler.queue_ready() == ()


# 25. EXCLUDED cannot requeue
def test_excluded_cannot_requeue(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.EXCLUDED)
    scheduler = CrawlScheduler(conn)

    with pytest.raises(InvalidStateTransitionError):
        scheduler.transition(url_id, CrawlState.QUEUED)
    assert scheduler.queue_ready() == ()


# 26. recover FETCHING -> FAILED_RETRYABLE
def test_recover_fetching_to_failed_retryable(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.FETCHING)
    scheduler = CrawlScheduler(conn)

    recovered = scheduler.recover_interrupted()
    assert len(recovered) == 1
    assert recovered[0].id == url_id
    assert recovered[0].crawl_state == CrawlState.FAILED_RETRYABLE


# 27. recover stable ordering
def test_recover_stable_ordering(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    id1 = insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.FETCHING)
    id2 = insert_url(conn, "https://bitmesra.ac.in/p2", state=CrawlState.FETCHING)
    id3 = insert_url(conn, "https://bitmesra.ac.in/p3", state=CrawlState.FETCHING)
    scheduler = CrawlScheduler(conn)

    recovered = scheduler.recover_interrupted()
    assert [r.id for r in recovered] == [id1, id2, id3]


# 28. repeated recovery idempotent
def test_repeated_recovery_idempotent(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    insert_url(conn, "https://bitmesra.ac.in/p1", state=CrawlState.FETCHING)
    scheduler = CrawlScheduler(conn)

    first = scheduler.recover_interrupted()
    assert len(first) == 1

    second = scheduler.recover_interrupted()
    assert second == ()


# 29. recovery does not change fetch_count
def test_recovery_does_not_change_fetch_count(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn,
        "https://bitmesra.ac.in/p1",
        state=CrawlState.FETCHING,
        fetch_count=1,
    )
    scheduler = CrawlScheduler(conn)

    recovered = scheduler.recover_interrupted()
    assert recovered[0].fetch_count == 1
    persisted = scheduler.get_url(url_id)
    assert persisted.fetch_count == 1


# 30. recovered retryable can queue and claim again
def test_recovered_retryable_can_queue_and_claim_again(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn,
        "https://bitmesra.ac.in/p1",
        state=CrawlState.FETCHING,
        fetch_count=1,
    )
    scheduler = CrawlScheduler(conn)

    recovered = scheduler.recover_interrupted()
    assert len(recovered) == 1

    queued = scheduler.queue_ready()
    assert len(queued) == 1
    assert queued[0].id == url_id
    assert queued[0].crawl_state == CrawlState.QUEUED

    claimed = scheduler.claim_next()
    assert claimed is not None
    assert claimed.id == url_id
    assert claimed.crawl_state == CrawlState.FETCHING


# 31. retry claim increments fetch_count a second time
def test_retry_claim_increments_fetch_count_second_time(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn,
        "https://bitmesra.ac.in/p1",
        state=CrawlState.FETCHING,
        fetch_count=1,
    )
    scheduler = CrawlScheduler(conn)

    scheduler.recover_interrupted()
    scheduler.queue_ready()
    claimed = scheduler.claim_next()
    assert claimed is not None
    assert claimed.id == url_id
    assert claimed.fetch_count == 2


# 32. successfully FETCHED item remains untouched across recovery/queue
def test_fetched_item_untouched_across_recovery_and_queue(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn,
        "https://bitmesra.ac.in/p1",
        state=CrawlState.FETCHED,
        fetch_count=1,
        fetched_at="2026-09-26T12:00:00+00:00",
    )
    scheduler = CrawlScheduler(conn)

    assert scheduler.recover_interrupted() == ()
    assert scheduler.queue_ready() == ()
    assert scheduler.claim_next() is None

    persisted = scheduler.get_url(url_id)
    assert persisted.crawl_state == CrawlState.FETCHED
    assert persisted.fetch_count == 1
    assert persisted.fetched_at == "2026-09-26T12:00:00+00:00"


# 33. caller-owned DB connection remains usable after scheduler calls
def test_caller_connection_remains_usable(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    scheduler = CrawlScheduler(conn)
    insert_url(conn, "https://bitmesra.ac.in/p1")
    scheduler.queue_ready()

    # Connection should still be open, foreign keys on, transactions operational
    cursor = conn.execute("SELECT COUNT(*) FROM urls")
    assert cursor.fetchone()[0] == 1


# 34. no network/socket/http imports or calls
def test_no_network_imports_in_scheduler() -> None:
    import bit_crawler.scheduler.scheduler as module

    source = Path(module.__file__).read_text(encoding="utf-8")
    assert "httpx" not in source
    assert "requests" not in source
    assert "urllib.request" not in source
    assert "socket" not in source
    assert "aiohttp" not in source


# 35. not found error on invalid or missing IDs
def test_scheduler_not_found_and_invalid_ids(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    scheduler = CrawlScheduler(conn)

    with pytest.raises(SchedulerNotFoundError):
        scheduler.get_url(99999)

    with pytest.raises(SchedulerValidationError, match="positive integer"):
        scheduler.get_url(-1)

    with pytest.raises(SchedulerValidationError, match="positive integer"):
        scheduler.get_url(True)  # type: ignore[arg-type]

    with pytest.raises(SchedulerNotFoundError):
        scheduler.mark_fetched(99999, fetched_at=FIXED_TIME)


# 36. transition QUEUED -> FETCHING increments fetch_count from 0 to 1
def test_transition_queued_to_fetching_increments_fetch_count_from_zero(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn, "https://bitmesra.ac.in/p1", state=CrawlState.QUEUED, fetch_count=0
    )
    scheduler = CrawlScheduler(conn)

    record = scheduler.transition(url_id, CrawlState.FETCHING)
    assert record.crawl_state == CrawlState.FETCHING
    assert record.fetch_count == 1
    assert scheduler.get_url(url_id).fetch_count == 1


# 37. transition QUEUED -> FETCHING increments fetch_count from 3 to 4
def test_transition_queued_to_fetching_increments_fetch_count_from_three(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn, "https://bitmesra.ac.in/p2", state=CrawlState.QUEUED, fetch_count=3
    )
    scheduler = CrawlScheduler(conn)

    record = scheduler.transition(url_id, CrawlState.FETCHING)
    assert record.crawl_state == CrawlState.FETCHING
    assert record.fetch_count == 4
    assert scheduler.get_url(url_id).fetch_count == 4


# 38. PENDING -> FETCHING remains rejected and fetch_count remains unchanged
def test_transition_pending_to_fetching_rejected_fetch_count_unchanged(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn, "https://bitmesra.ac.in/p3", state=CrawlState.PENDING, fetch_count=2
    )
    scheduler = CrawlScheduler(conn)

    with pytest.raises(InvalidStateTransitionError):
        scheduler.transition(url_id, CrawlState.FETCHING)

    persisted = scheduler.get_url(url_id)
    assert persisted.crawl_state == CrawlState.PENDING
    assert persisted.fetch_count == 2


# 39. claim_next() increments exactly once, not twice
def test_claim_next_increments_exactly_once(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    conn, _ = db_conn
    url_id = insert_url(
        conn, "https://bitmesra.ac.in/p4", state=CrawlState.QUEUED, fetch_count=1
    )
    scheduler = CrawlScheduler(conn)

    claimed = scheduler.claim_next()
    assert claimed is not None
    assert claimed.id == url_id
    assert claimed.fetch_count == 2
    assert scheduler.get_url(url_id).fetch_count == 2


# CRAWL-016A: invocation-scoped queueing


def test_queue_pending_excludes_failed_retryable(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    """queue_pending queues new pending work but defers retryable work."""
    conn, _ = db_conn
    pending_id = insert_url(
        conn,
        "https://bitmesra.ac.in/pending-only",
        state=CrawlState.PENDING,
    )
    retry_id = insert_url(
        conn,
        "https://bitmesra.ac.in/retry-next-invocation",
        state=CrawlState.FAILED_RETRYABLE,
    )
    scheduler = CrawlScheduler(conn)

    queued = scheduler.queue_pending()

    assert [record.id for record in queued] == [pending_id]
    assert scheduler.get_url(pending_id).crawl_state == CrawlState.QUEUED
    assert scheduler.get_url(retry_id).crawl_state == CrawlState.FAILED_RETRYABLE


def test_queue_pending_preserves_id_order(
    db_conn: tuple[sqlite3.Connection, Path],
) -> None:
    """queue_pending returns pending rows in deterministic URL-id order."""
    conn, _ = db_conn
    first = insert_url(conn, "https://bitmesra.ac.in/pending-a")
    insert_url(
        conn,
        "https://bitmesra.ac.in/retry-between",
        state=CrawlState.FAILED_RETRYABLE,
    )
    third = insert_url(conn, "https://bitmesra.ac.in/pending-b")
    scheduler = CrawlScheduler(conn)

    queued = scheduler.queue_pending()

    assert [record.id for record in queued] == [first, third]


@pytest.mark.parametrize("bad_limit", [0, -1, True, False, "2", 1.5])
def test_queue_pending_rejects_invalid_limit(
    db_conn: tuple[sqlite3.Connection, Path],
    bad_limit: object,
) -> None:
    """queue_pending applies the same strict limit validation as queue_ready."""
    conn, _ = db_conn
    scheduler = CrawlScheduler(conn)

    with pytest.raises(SchedulerValidationError, match="limit"):
        scheduler.queue_pending(limit=bad_limit)  # type: ignore[arg-type]

"""Offline Gate 3 status and readiness inspection (CRAWL-017B).

Strictly read-only inspection of crawler SQLite database and optional Gate 3
report artifacts on disk without migration, reconciliation, network activity,
or database mutation.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Final

GATE3_REPORT_FILES: Final[tuple[str, ...]] = (
    "assets.csv",
    "discovered_urls.csv",
    "documents.csv",
    "external_hosts.csv",
    "failures.csv",
    "malformed_review.csv",
    "protected_services.csv",
    "provenance_completeness.csv",
    "route_families.csv",
    "statuses.csv",
    "summary.json",
    "template_junk_candidates.csv",
    "unfetched_candidates.csv",
)

STATUS_DB_BUSY: Final[str] = "DB_BUSY"
STATUS_RESUME_REQUIRED: Final[str] = "RESUME_REQUIRED"
STATUS_PROVENANCE_REVIEW_REQUIRED: Final[str] = "PROVENANCE_REVIEW_REQUIRED"
STATUS_REPORTS_REQUIRED: Final[str] = "REPORTS_REQUIRED"
STATUS_READY_FOR_GATE3_REVIEW: Final[str] = "READY_FOR_GATE3_REVIEW"

NEXT_ACTIONS: Final[dict[str, str]] = {
    STATUS_DB_BUSY: "retry status later.",
    STATUS_RESUME_REQUIRED: "rerun CRAWL-017 using same DB/run-id.",
    STATUS_PROVENANCE_REVIEW_REQUIRED: "investigate provenance before freeze.",
    STATUS_REPORTS_REQUIRED: (
        "generate/verify final reports through normal CRAWL-017 completion path."
    ),
    STATUS_READY_FOR_GATE3_REVIEW: (
        "perform human evidence review; do not automatically start Gate 4."
    ),
}


@dataclass(frozen=True)
class Gate3StatusResult:
    """Immutable data record summarizing Gate 3 discovery status."""

    database_path: Path
    status: str
    total_registered_urls: int = 0
    remaining_work: int = 0
    fetched: int = 0
    pending: int = 0
    queued: int = 0
    fetching: int = 0
    failed_retryable: int = 0
    failed_terminal: int = 0
    review_required: int = 0
    excluded: int = 0
    document_count: int = 0
    asset_count: int = 0
    external_count: int = 0
    protected_count: int = 0
    template_junk_count: int = 0
    provenance_missing_count: int = 0
    queue_exhausted: bool = False
    reports_checked: bool = False
    reports_present_count: int = 0
    missing_reports: tuple[str, ...] = ()
    report_set_complete: bool = False
    busy_message: str | None = None

    @classmethod
    def busy(cls, db_path: Path) -> Gate3StatusResult:
        """Construct a DB_BUSY status result."""
        return cls(
            database_path=db_path,
            status=STATUS_DB_BUSY,
            busy_message="database is busy; retry status later.",
        )


def _is_sqlite_busy_error(exc: Exception) -> bool:
    """Determine if an exception is an operational lock/busy error."""
    if isinstance(exc, sqlite3.OperationalError):
        msg = str(exc).lower()
        return "busy" in msg or "locked" in msg
    return False


def get_gate3_status(
    db_path: Path,
    reports_dir: Path | None = None,
) -> Gate3StatusResult:
    """Read Gate 3 discovery state from SQLite database and report directory.

    Opens SQLite in strictly read-only mode (mode=ro URI). Does not migrate,
    does not create files, and does not perform recovery writes.
    """
    if not db_path.exists():
        raise FileNotFoundError(f"Database file does not exist: {db_path}")
    if not db_path.is_file():
        raise ValueError(f"Database path is not a file: {db_path}")

    # Inspect reports directory if supplied
    reports_checked = reports_dir is not None
    missing_reports: list[str] = []
    reports_present_count = 0
    report_set_complete = False

    if reports_checked and reports_dir is not None:
        for name in sorted(GATE3_REPORT_FILES):
            if (reports_dir / name).is_file():
                reports_present_count += 1
            else:
                missing_reports.append(name)
        report_set_complete = len(missing_reports) == 0

    resolved = db_path.resolve()
    db_uri = f"file:{resolved.as_posix()}?mode=ro"

    try:
        conn = sqlite3.connect(db_uri, uri=True, autocommit=True)
    except Exception as exc:
        if _is_sqlite_busy_error(exc):
            return Gate3StatusResult.busy(db_path)
        raise

    try:
        # Verify required tables exist without running migrations
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name IN ('urls', 'discoveries')"
        )
        existing_tables = {row[0] for row in cursor.fetchall()}
        if "urls" not in existing_tables or "discoveries" not in existing_tables:
            raise RuntimeError(
                "Required tables ('urls', 'discoveries') not found in database; "
                "cannot inspect status without migrations."
            )

        def count_query(sql: str) -> int:
            row = conn.execute(sql).fetchone()
            return int(row[0]) if row else 0

        total_registered_urls = count_query("SELECT COUNT(*) FROM urls")
        fetched = count_query("SELECT COUNT(*) FROM urls WHERE crawl_state = 'fetched'")
        pending = count_query("SELECT COUNT(*) FROM urls WHERE crawl_state = 'pending'")
        queued = count_query("SELECT COUNT(*) FROM urls WHERE crawl_state = 'queued'")
        fetching = count_query(
            "SELECT COUNT(*) FROM urls WHERE crawl_state = 'fetching'"
        )
        failed_retryable = count_query(
            "SELECT COUNT(*) FROM urls WHERE crawl_state = 'failed_retryable'"
        )
        failed_terminal = count_query(
            "SELECT COUNT(*) FROM urls WHERE crawl_state = 'failed_terminal'"
        )
        review_required = count_query(
            "SELECT COUNT(*) FROM urls WHERE crawl_state = 'review_required'"
        )
        excluded = count_query(
            "SELECT COUNT(*) FROM urls WHERE crawl_state = 'excluded'"
        )

        document_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE classification = 'document'"
        )
        asset_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE classification = 'asset'"
        )
        external_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE classification IN "
            "('external_reference', 'external_service')"
        )
        protected_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE classification = 'protected_service'"
        )
        template_junk_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE classification = "
            "'legacy_template_junk_candidate'"
        )
        provenance_missing_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE id NOT IN "
            "(SELECT DISTINCT url_id FROM discoveries)"
        )

    except Exception as exc:
        if _is_sqlite_busy_error(exc):
            return Gate3StatusResult.busy(db_path)
        raise
    finally:
        conn.close()

    remaining_work = pending + queued + fetching + failed_retryable
    queue_exhausted = remaining_work == 0

    if not queue_exhausted:
        status = STATUS_RESUME_REQUIRED
    elif provenance_missing_count > 0:
        status = STATUS_PROVENANCE_REVIEW_REQUIRED
    elif reports_checked and not report_set_complete:
        status = STATUS_REPORTS_REQUIRED
    else:
        status = STATUS_READY_FOR_GATE3_REVIEW

    return Gate3StatusResult(
        database_path=db_path,
        status=status,
        total_registered_urls=total_registered_urls,
        remaining_work=remaining_work,
        fetched=fetched,
        pending=pending,
        queued=queued,
        fetching=fetching,
        failed_retryable=failed_retryable,
        failed_terminal=failed_terminal,
        review_required=review_required,
        excluded=excluded,
        document_count=document_count,
        asset_count=asset_count,
        external_count=external_count,
        protected_count=protected_count,
        template_junk_count=template_junk_count,
        provenance_missing_count=provenance_missing_count,
        queue_exhausted=queue_exhausted,
        reports_checked=reports_checked,
        reports_present_count=reports_present_count,
        missing_reports=tuple(missing_reports),
        report_set_complete=report_set_complete,
    )


def format_gate3_status(result: Gate3StatusResult) -> str:
    """Format Gate3StatusResult into deterministic human-readable text."""
    banner = (
        "============================================================\n"
        "BIT MESRA CRAWLER \u2014 GATE 3 STATUS\n"
        "============================================================\n"
    )

    if result.status == STATUS_DB_BUSY:
        msg = result.busy_message or "database is busy; retry status later."
        body = (
            f"database: {result.database_path}\n"
            f"read mode: read-only\n"
            f"status: {result.status}\n"
            f"message: {msg}\n"
        )
        footer = "============================================================\n"
        action_text = NEXT_ACTIONS[result.status]
        next_action = f"\nNext action:\n- for {result.status}: {action_text}\n"
        return f"{banner}{body}{footer}{next_action}"

    q_ex = "yes" if result.queue_exhausted else "no"
    r_ch = "yes" if result.reports_checked else "no"

    if result.reports_checked:
        r_pres = f"{result.reports_present_count}/13"
        r_miss = ", ".join(result.missing_reports) if result.missing_reports else "none"
    else:
        r_pres = "N/A (reports not checked)"
        r_miss = "none (reports not checked)"

    body = (
        f"database: {result.database_path}\n"
        f"read mode: read-only\n"
        f"status: {result.status}\n"
        f"total registered URLs: {result.total_registered_urls}\n"
        f"remaining work: {result.remaining_work}\n"
        f"fetched: {result.fetched}\n"
        f"pending: {result.pending}\n"
        f"queued: {result.queued}\n"
        f"fetching: {result.fetching}\n"
        f"failed_retryable: {result.failed_retryable}\n"
        f"failed_terminal: {result.failed_terminal}\n"
        f"review_required: {result.review_required}\n"
        f"excluded: {result.excluded}\n"
        f"document count: {result.document_count}\n"
        f"asset count: {result.asset_count}\n"
        f"external count: {result.external_count}\n"
        f"protected count: {result.protected_count}\n"
        f"template junk candidates: {result.template_junk_count}\n"
        f"provenance missing count: {result.provenance_missing_count}\n"
        f"queue exhausted: {q_ex}\n"
        f"reports checked: {r_ch}\n"
        f"report files present: {r_pres}\n"
        f"missing reports: {r_miss}\n"
    )
    footer = "============================================================\n"

    notice = ""
    if result.status == STATUS_READY_FOR_GATE3_REVIEW and not result.reports_checked:
        notice = "\nNotice: DB-level readiness only; reports were not checked.\n"

    next_action = (
        f"\nNext action:\n- for {result.status}: {NEXT_ACTIONS[result.status]}\n"
    )

    return f"{banner}{body}{footer}{notice}{next_action}"


__all__ = [
    "GATE3_REPORT_FILES",
    "NEXT_ACTIONS",
    "STATUS_DB_BUSY",
    "STATUS_PROVENANCE_REVIEW_REQUIRED",
    "STATUS_READY_FOR_GATE3_REVIEW",
    "STATUS_REPORTS_REQUIRED",
    "STATUS_RESUME_REQUIRED",
    "Gate3StatusResult",
    "format_gate3_status",
    "get_gate3_status",
]

"""Classification reconciliation for imported reconnaissance seeds (CRAWL-017).

Reconciles all registered URLs against deterministic CRAWL-014 classification.
Ensures that only in-scope internal PAGE candidates remain schedulable (PENDING),
while documents, assets, external hosts, protected services, and template junk
are marked EXCLUDED without altering their identities or provenance.

Durable safety decisions (EXCLUDED, REVIEW_REQUIRED, FAILED_TERMINAL, FETCHED)
are NEVER reopened to PENDING merely because a URL classifies as PAGE,
with the narrow exception of false-positive protected_service recovery (CRAWL-017A).
"""

from __future__ import annotations

import sqlite3
from urllib.parse import urlsplit

from bit_crawler.classification.classifier import classify_url
from bit_crawler.normalization.url import normalize_url
from bit_crawler.registry.enums import CrawlState, UrlClassification
from bit_crawler.scope.policy import ALLOWED_HOST


def reconcile_url_classifications(connection: sqlite3.Connection) -> int:
    """Reconcile classification and eligibility for all registered URLs.

    Recomputes classification deterministically with CRAWL-014.
    If the recomputed classification is NOT a safe internal PAGE:
    any currently schedulable/retryable queue state (PENDING, QUEUED,
    FAILED_RETRYABLE) is moved to EXCLUDED to prevent fetching.

    Durable safety and terminal states (EXCLUDED, REVIEW_REQUIRED,
    FAILED_TERMINAL, FETCHED) are NEVER reopened to PENDING merely because
    the classification is PAGE.

    Returns the number of rows updated in the `urls` table.
    """
    cursor = connection.cursor()
    rows = cursor.execute(
        "SELECT id, raw_url, normalized_url, classification, crawl_state, "
        "fetch_count, http_status, error_code "
        "FROM urls ORDER BY id ASC"
    ).fetchall()

    updates: list[tuple[str, str, int]] = []
    for (
        url_id,
        raw_url,
        norm_url,
        cur_cls,
        cur_state,
        fetch_count,
        http_status,
        error_code,
    ) in rows:
        decision = classify_url(raw_url, normalization_result=normalize_url(raw_url))
        cls_val = decision.classification.value

        # Internal schedulable page check
        is_internal = urlsplit(norm_url).hostname == ALLOWED_HOST
        is_schedulable_page = (
            decision.classification == UrlClassification.PAGE and is_internal
        )

        target_state = cur_state
        if not is_schedulable_page:
            # Prevent non-pages from being queued or fetched
            if cur_state in (
                CrawlState.PENDING.value,
                CrawlState.QUEUED.value,
                CrawlState.FAILED_RETRYABLE.value,
            ):
                target_state = CrawlState.EXCLUDED.value
        elif (
            cur_state == CrawlState.EXCLUDED.value
            and cur_cls == UrlClassification.PROTECTED_SERVICE.value
            and fetch_count == 0
            and http_status is None
            and error_code is None
        ):
            # Safe recovery guard (CRAWL-017A):
            # Reopen previously persisted false-positive protected_service exclusion
            # to PENDING only when it is a safe internal page with zero fetch activity
            # and no durable error code.
            target_state = CrawlState.PENDING.value

        if cls_val != cur_cls or target_state != cur_state:
            updates.append((cls_val, target_state, url_id))

    if updates:
        connection.execute("BEGIN IMMEDIATE")
        try:
            cursor.executemany(
                "UPDATE urls SET classification = ?, crawl_state = ? WHERE id = ?",
                updates,
            )
            connection.execute("COMMIT")
        except Exception:
            connection.execute("ROLLBACK")
            raise

    return len(updates)


__all__ = ["reconcile_url_classifications"]

"""Deterministic offline discovery report generator (CRAWL-015).

Generates human-reviewable CSV and JSON evidence from the crawler SQLite
registry using CRAWL-014 deterministic classification logic.

Pure, read-only projection; zero database mutation, zero network requests.
"""

from __future__ import annotations

import csv
import io
import json
import sqlite3
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from bit_crawler.classification import ClassificationDecision, classify_url
from bit_crawler.registry.enums import CrawlState, UrlClassification
from bit_crawler.reports.errors import ReportDataError, ReportValidationError
from bit_crawler.reports.models import DiscoveryReportBundle, ReportWriteResult


class DiscoveryReportGenerator:
    """Read-only generator producing deterministic discovery report bundles."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise ReportValidationError(
                f"Expected sqlite3.Connection, got {type(connection).__name__}"
            )
        self._connection = connection

    def generate_reports(self) -> DiscoveryReportBundle:
        """Construct all seven discovery report artifacts from the SQLite registry.

        Strictly read-only; executes only SELECT queries and does not close or
        mutate the caller's connection.
        """
        try:
            cursor = self._connection.cursor()
            cursor.execute(
                """
                SELECT
                    id,
                    raw_url,
                    normalized_url,
                    host,
                    crawl_state,
                    http_status,
                    content_type,
                    error_code,
                    error_detail,
                    fetch_count
                FROM urls
                ORDER BY id ASC
                """
            )
            raw_rows = cursor.fetchall()
        except sqlite3.OperationalError as exc:
            raise ReportDataError(
                f"Database query failed on 'urls' table: {exc}"
            ) from exc
        except sqlite3.Error as exc:
            raise ReportValidationError(f"Database access error: {exc}") from exc

        # Process and classify rows
        records: list[dict[str, Any]] = []
        for row in raw_rows:
            url_id = row[0]
            raw_url = row[1]
            try:
                decision = classify_url(raw_url)
            except Exception as exc:
                raise ReportDataError(
                    f"Failed to classify URL with id={url_id} "
                    f"(raw_url={raw_url!r}): {exc}"
                ) from exc

            records.append(
                {
                    "url_id": url_id,
                    "raw_url": raw_url,
                    "normalized_url": row[2],
                    "host": row[3],
                    "crawl_state": row[4],
                    "http_status": row[5],
                    "content_type": row[6],
                    "error_code": row[7],
                    "error_detail": row[8],
                    "fetch_count": row[9],
                    "decision": decision,
                }
            )

        # 1. Summary counts
        total_urls = len(records)
        crawl_state_counts: dict[str, int] = {s.value: 0 for s in CrawlState}
        classification_counts: dict[str, int] = {c.value: 0 for c in UrlClassification}

        known_route_families: set[str] = set()
        unknown_route_families: set[str] = set()
        all_route_families: set[str] = set()
        external_hosts_set: set[str] = set()

        document_count = 0
        external_reference_count = 0
        external_service_count = 0
        template_junk_candidate_count = 0
        failed_retryable_count = 0
        failed_terminal_count = 0
        review_required_count = 0
        broken_http_response_count = 0

        route_family_map: dict[str, tuple[bool, int]] = {}
        external_host_map: dict[tuple[str, str], int] = {}
        failure_items: list[dict[str, Any]] = []
        document_items: list[dict[str, Any]] = []
        template_junk_items: list[dict[str, Any]] = []

        for rec in records:
            cstate = rec["crawl_state"]
            if cstate in crawl_state_counts:
                crawl_state_counts[cstate] += 1
            else:
                crawl_state_counts[cstate] = 1

            dec: ClassificationDecision = rec["decision"]
            classification_counts[dec.classification.value] += 1

            # Route family tracking for internal page candidates
            if dec.classification in (
                UrlClassification.PAGE,
                UrlClassification.LEGACY_TEMPLATE_JUNK_CANDIDATE,
            ):
                if dec.route_family is not None:
                    all_route_families.add(dec.route_family)
                    if dec.known_route_family:
                        known_route_families.add(dec.route_family)
                    else:
                        unknown_route_families.add(dec.route_family)

                    if dec.route_family in route_family_map:
                        known_val, cur_cnt = route_family_map[dec.route_family]
                        route_family_map[dec.route_family] = (
                            known_val,
                            cur_cnt + 1,
                        )
                    else:
                        route_family_map[dec.route_family] = (
                            dec.known_route_family,
                            1,
                        )

            # Document count & list
            if dec.classification == UrlClassification.DOCUMENT:
                document_count += 1
                document_items.append(rec)

            # External reference count & host tracking
            if dec.classification == UrlClassification.EXTERNAL_REFERENCE:
                external_reference_count += 1
                norm_u = rec["normalized_url"]
                host = (
                    urlsplit(norm_u).hostname
                    if norm_u
                    else (urlsplit(rec["raw_url"]).hostname or rec["host"])
                )
                host_lower = (host or "").lower()
                external_hosts_set.add(host_lower)
                key = (host_lower, dec.classification.value)
                external_host_map[key] = external_host_map.get(key, 0) + 1

            # External service count & host tracking
            if dec.classification == UrlClassification.EXTERNAL_SERVICE:
                external_service_count += 1
                norm_u = rec["normalized_url"]
                host = (
                    urlsplit(norm_u).hostname
                    if norm_u
                    else (urlsplit(rec["raw_url"]).hostname or rec["host"])
                )
                host_lower = (host or "").lower()
                external_hosts_set.add(host_lower)
                key = (host_lower, dec.classification.value)
                external_host_map[key] = external_host_map.get(key, 0) + 1

            # Template junk candidates
            if dec.classification == UrlClassification.LEGACY_TEMPLATE_JUNK_CANDIDATE:
                template_junk_candidate_count += 1
                template_junk_items.append(rec)

            # Failure conditions
            is_failure = (
                cstate
                in (
                    CrawlState.FAILED_RETRYABLE.value,
                    CrawlState.FAILED_TERMINAL.value,
                    CrawlState.REVIEW_REQUIRED.value,
                )
                or rec["error_code"] is not None
                or (rec["http_status"] is not None and rec["http_status"] >= 400)
            )
            if is_failure:
                failure_items.append(rec)

            if cstate == CrawlState.FAILED_RETRYABLE.value:
                failed_retryable_count += 1
            elif cstate == CrawlState.FAILED_TERMINAL.value:
                failed_terminal_count += 1
            elif cstate == CrawlState.REVIEW_REQUIRED.value:
                review_required_count += 1

            if rec["http_status"] is not None and rec["http_status"] >= 400:
                broken_http_response_count += 1

        # Build summary.json
        summary_data: dict[str, Any] = {
            "broken_http_response_count": broken_http_response_count,
            "classification_counts": classification_counts,
            "crawl_state_counts": crawl_state_counts,
            "document_count": document_count,
            "external_host_count": len(external_hosts_set),
            "external_reference_count": external_reference_count,
            "external_service_count": external_service_count,
            "failed_retryable_count": failed_retryable_count,
            "failed_terminal_count": failed_terminal_count,
            "known_route_family_count": len(known_route_families),
            "review_required_count": review_required_count,
            "route_family_count": len(all_route_families),
            "template_junk_candidate_count": template_junk_candidate_count,
            "total_urls": total_urls,
            "unknown_route_family_count": len(unknown_route_families),
        }
        summary_json = json.dumps(summary_data, indent=2, sort_keys=True) + "\n"

        # Build statuses.csv
        status_buf = io.StringIO()
        status_writer = csv.writer(status_buf, lineterminator="\n")
        status_writer.writerow(["crawl_state", "count"])
        for state in CrawlState:
            cnt = crawl_state_counts.get(state.value, 0)
            status_writer.writerow([state.value, cnt])
        statuses_csv = status_buf.getvalue()

        # Build route_families.csv (case-sensitive stable sort)
        rf_buf = io.StringIO()
        rf_writer = csv.writer(rf_buf, lineterminator="\n")
        rf_writer.writerow(["route_family", "known_route_family", "count"])
        for family in sorted(route_family_map.keys()):
            known_flag, count = route_family_map[family]
            rf_writer.writerow([family, known_flag, count])
        route_families_csv = rf_buf.getvalue()

        # Build failures.csv (ascending url_id)
        fail_buf = io.StringIO()
        fail_writer = csv.writer(fail_buf, lineterminator="\n")
        fail_writer.writerow(
            [
                "url_id",
                "raw_url",
                "normalized_url",
                "crawl_state",
                "http_status",
                "content_type",
                "error_code",
                "error_detail",
                "fetch_count",
            ]
        )
        for item in failure_items:
            norm_val = (
                item["normalized_url"] if item["normalized_url"] is not None else ""
            )
            hs_val = item["http_status"] if item["http_status"] is not None else ""
            ct_val = item["content_type"] if item["content_type"] is not None else ""
            ec_val = item["error_code"] if item["error_code"] is not None else ""
            ed_val = item["error_detail"] if item["error_detail"] is not None else ""
            fail_writer.writerow(
                [
                    item["url_id"],
                    item["raw_url"],
                    norm_val,
                    item["crawl_state"],
                    hs_val,
                    ct_val,
                    ec_val,
                    ed_val,
                    item["fetch_count"],
                ]
            )
        failures_csv = fail_buf.getvalue()

        # Build documents.csv (ascending url_id)
        doc_buf = io.StringIO()
        doc_writer = csv.writer(doc_buf, lineterminator="\n")
        doc_writer.writerow(
            [
                "url_id",
                "raw_url",
                "normalized_url",
                "crawl_state",
                "http_status",
                "content_type",
            ]
        )
        for item in document_items:
            norm_val = (
                item["normalized_url"] if item["normalized_url"] is not None else ""
            )
            hs_val = item["http_status"] if item["http_status"] is not None else ""
            ct_val = item["content_type"] if item["content_type"] is not None else ""
            doc_writer.writerow(
                [
                    item["url_id"],
                    item["raw_url"],
                    norm_val,
                    item["crawl_state"],
                    hs_val,
                    ct_val,
                ]
            )
        documents_csv = doc_buf.getvalue()

        # Build external_hosts.csv (sorted by host then classification)
        eh_buf = io.StringIO()
        eh_writer = csv.writer(eh_buf, lineterminator="\n")
        eh_writer.writerow(["host", "classification", "count"])
        for (host_str, class_str), count in sorted(external_host_map.items()):
            eh_writer.writerow([host_str, class_str, count])
        external_hosts_csv = eh_buf.getvalue()

        # Build template_junk_candidates.csv (ascending url_id)
        tj_buf = io.StringIO()
        tj_writer = csv.writer(tj_buf, lineterminator="\n")
        tj_writer.writerow(
            [
                "url_id",
                "raw_url",
                "normalized_url",
                "route_family",
                "known_route_family",
                "crawl_state",
                "http_status",
                "reasons",
            ]
        )
        for item in template_junk_items:
            dec = item["decision"]
            norm_val = (
                item["normalized_url"] if item["normalized_url"] is not None else ""
            )
            rf_val = dec.route_family if dec.route_family is not None else ""
            hs_val = item["http_status"] if item["http_status"] is not None else ""
            reasons_json = json.dumps(list(dec.reasons), separators=(",", ":"))
            tj_writer.writerow(
                [
                    item["url_id"],
                    item["raw_url"],
                    norm_val,
                    rf_val,
                    dec.known_route_family,
                    item["crawl_state"],
                    hs_val,
                    reasons_json,
                ]
            )
        template_junk_candidates_csv = tj_buf.getvalue()

        return DiscoveryReportBundle(
            summary_json=summary_json,
            statuses_csv=statuses_csv,
            route_families_csv=route_families_csv,
            failures_csv=failures_csv,
            documents_csv=documents_csv,
            external_hosts_csv=external_hosts_csv,
            template_junk_candidates_csv=template_junk_candidates_csv,
        )

    def write_reports(self, output_dir: Path | str) -> ReportWriteResult:
        """Generate reports and write them to output_dir."""
        bundle = self.generate_reports()
        return bundle.write_to(output_dir)


__all__ = ["DiscoveryReportGenerator"]

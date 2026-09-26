"""Deterministic offline discovery report generator (CRAWL-015, CRAWL-017).

Generates human-reviewable CSV and JSON evidence from the crawler SQLite
registry using CRAWL-014 deterministic classification logic.

Pure, read-only projection; zero database mutation, zero network requests.
"""

from __future__ import annotations

import csv
import io
import json
import sqlite3
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from bit_crawler.classification import classify_url
from bit_crawler.recon.models import ReconImportIssue
from bit_crawler.registry.enums import CrawlState, UrlClassification
from bit_crawler.reports.errors import ReportDataError, ReportValidationError
from bit_crawler.reports.models import DiscoveryReportBundle, ReportWriteResult

ALLOWED_HOST = "bitmesra.ac.in"


class DiscoveryReportGenerator:
    """Read-only generator producing deterministic discovery report bundles."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        *,
        include_gate3: bool = False,
        recon_review_issues: Sequence[ReconImportIssue] | None = None,
    ) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise ReportValidationError(
                f"Expected sqlite3.Connection, got {type(connection).__name__}"
            )
        self._connection = connection
        self._include_gate3 = include_gate3
        self._recon_review_issues: tuple[ReconImportIssue, ...] = tuple(
            recon_review_issues or ()
        )

    def generate_reports(
        self,
        *,
        include_gate3: bool | None = None,
        recon_review_issues: Sequence[ReconImportIssue] | None = None,
    ) -> DiscoveryReportBundle:
        """Construct discovery report artifacts from the SQLite registry.

        Strictly read-only; executes only SELECT queries and does not close or
        mutate the caller's connection.
        """
        gate3 = self._include_gate3 if include_gate3 is None else include_gate3
        issues = (
            self._recon_review_issues
            if recon_review_issues is None
            else tuple(recon_review_issues)
        )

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
                    fetch_count,
                    first_seen_at,
                    last_seen_at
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

        # Query discovery counts per url_id for provenance completeness
        discovery_counts: dict[int, int] = {}
        try:
            cursor.execute("SELECT url_id, COUNT(*) FROM discoveries GROUP BY url_id")
            for r in cursor.fetchall():
                discovery_counts[r[0]] = r[1]
        except sqlite3.OperationalError:
            # If discoveries table does not exist or has issues
            pass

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
                    "first_seen_at": row[10],
                    "last_seen_at": row[11],
                    "decision": decision,
                    "discovery_count": discovery_counts.get(url_id, 0),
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
        asset_count = 0
        protected_service_count = 0
        external_reference_count = 0
        external_service_count = 0
        template_junk_candidate_count = 0
        failed_retryable_count = 0
        failed_terminal_count = 0
        review_required_count = 0
        broken_http_response_count = 0
        provenance_missing_count = 0
        unfetched_candidate_count = 0

        route_family_map: dict[str, tuple[bool, int]] = {}
        external_host_map: dict[tuple[str, str], int] = {}
        failure_items: list[dict[str, Any]] = []
        document_items: list[dict[str, Any]] = []
        asset_items: list[dict[str, Any]] = []
        protected_items: list[dict[str, Any]] = []
        malformed_review_items: list[dict[str, Any]] = []
        unfetched_items: list[dict[str, Any]] = []
        provenance_missing_items: list[dict[str, Any]] = []
        template_junk_items: list[dict[str, Any]] = []

        for rec in records:
            dec = rec["decision"]
            cstate = rec["crawl_state"]
            host = rec["host"]

            # Crawl state tracking
            if cstate in crawl_state_counts:
                crawl_state_counts[cstate] += 1

            # Classification tracking
            classification_counts[dec.classification.value] += 1

            # Route family tracking (internal pages only)
            if dec.route_family is not None:
                rf = dec.route_family
                all_route_families.add(rf)
                if dec.known_route_family:
                    known_route_families.add(rf)
                else:
                    unknown_route_families.add(rf)

                if rf not in route_family_map:
                    route_family_map[rf] = (dec.known_route_family, 1)
                else:
                    known_flag, cur_cnt = route_family_map[rf]
                    route_family_map[rf] = (known_flag, cur_cnt + 1)

            # Document tracking
            if dec.classification == UrlClassification.DOCUMENT:
                document_count += 1
                document_items.append(rec)

            # Asset tracking (Gate 3)
            if dec.classification == UrlClassification.ASSET:
                asset_count += 1
                asset_items.append(rec)

            # Protected service tracking (Gate 3)
            if dec.classification == UrlClassification.PROTECTED_SERVICE:
                protected_service_count += 1
                protected_items.append(rec)

            # External host tracking
            if dec.classification == UrlClassification.EXTERNAL_REFERENCE:
                external_reference_count += 1
            elif dec.classification == UrlClassification.EXTERNAL_SERVICE:
                external_service_count += 1

            if dec.classification in (
                UrlClassification.EXTERNAL_REFERENCE,
                UrlClassification.EXTERNAL_SERVICE,
            ):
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

            # Gate 3: Malformed review items
            if (
                dec.classification == UrlClassification.MALFORMED
                or cstate == CrawlState.REVIEW_REQUIRED.value
            ):
                malformed_review_items.append(rec)

            # Gate 3: Unfetched internal PAGE candidates
            is_internal_host = (host or "").lower() in (
                ALLOWED_HOST,
                f"www.{ALLOWED_HOST}",
            )
            if (
                dec.classification == UrlClassification.PAGE
                and is_internal_host
                and cstate
                in (
                    CrawlState.PENDING.value,
                    CrawlState.QUEUED.value,
                    CrawlState.FETCHING.value,
                    CrawlState.FAILED_RETRYABLE.value,
                )
            ):
                unfetched_candidate_count += 1
                unfetched_items.append(rec)

            # Gate 3: Provenance completeness tracking
            if rec["discovery_count"] == 0:
                provenance_missing_count += 1
                provenance_missing_items.append(rec)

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
        if gate3:
            summary_data["asset_count"] = asset_count
            summary_data["protected_service_count"] = protected_service_count
            summary_data["provenance_missing_count"] = provenance_missing_count
            summary_data["unfetched_candidate_count"] = unfetched_candidate_count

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
            norm_val = item["normalized_url"] or ""
            hs_val = item["http_status"] if item["http_status"] is not None else ""
            ct_val = item["content_type"] or ""
            ec_val = item["error_code"] or ""
            ed_val = item["error_detail"] or ""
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
            norm_val = item["normalized_url"] or ""
            hs_val = item["http_status"] if item["http_status"] is not None else ""
            ct_val = item["content_type"] or ""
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
            norm_val = item["normalized_url"] or ""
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

        # Optional Gate 3 reports
        discovered_urls_csv = None
        assets_csv = None
        protected_services_csv = None
        malformed_review_csv = None
        unfetched_candidates_csv = None
        provenance_completeness_csv = None

        if gate3:
            # 1. discovered_urls.csv (ascending url_id)
            du_buf = io.StringIO()
            du_writer = csv.writer(du_buf, lineterminator="\n")
            du_writer.writerow(
                [
                    "url_id",
                    "raw_url",
                    "normalized_url",
                    "classification",
                    "crawl_state",
                    "http_status",
                    "content_type",
                    "first_seen_at",
                    "last_seen_at",
                    "fetch_count",
                ]
            )
            for item in records:
                hs_val = item["http_status"] if item["http_status"] is not None else ""
                du_writer.writerow(
                    [
                        item["url_id"],
                        item["raw_url"],
                        item["normalized_url"] or "",
                        item["decision"].classification.value,
                        item["crawl_state"],
                        hs_val,
                        item["content_type"] or "",
                        item["first_seen_at"] or "",
                        item["last_seen_at"] or "",
                        item["fetch_count"],
                    ]
                )
            discovered_urls_csv = du_buf.getvalue()

            # 2. assets.csv (ascending url_id)
            ast_buf = io.StringIO()
            ast_writer = csv.writer(ast_buf, lineterminator="\n")
            ast_writer.writerow(
                [
                    "url_id",
                    "raw_url",
                    "normalized_url",
                    "crawl_state",
                    "http_status",
                    "content_type",
                    "content_type_hint",
                ]
            )
            for item in asset_items:
                hs_val = item["http_status"] if item["http_status"] is not None else ""
                ast_writer.writerow(
                    [
                        item["url_id"],
                        item["raw_url"],
                        item["normalized_url"] or "",
                        item["crawl_state"],
                        hs_val,
                        item["content_type"] or "",
                        item["decision"].content_type_hint or "",
                    ]
                )
            assets_csv = ast_buf.getvalue()

            # 3. protected_services.csv (ascending url_id)
            ps_buf = io.StringIO()
            ps_writer = csv.writer(ps_buf, lineterminator="\n")
            ps_writer.writerow(
                [
                    "url_id",
                    "raw_url",
                    "normalized_url",
                    "crawl_state",
                    "http_status",
                    "reasons",
                ]
            )
            for item in protected_items:
                hs_val = item["http_status"] if item["http_status"] is not None else ""
                ps_writer.writerow(
                    [
                        item["url_id"],
                        item["raw_url"],
                        item["normalized_url"] or "",
                        item["crawl_state"],
                        hs_val,
                        json.dumps(
                            list(item["decision"].reasons), separators=(",", ":")
                        ),
                    ]
                )
            protected_services_csv = ps_buf.getvalue()

            # 4. malformed_review.csv (deterministic sorting across DB and recon issues)
            mr_buf = io.StringIO()
            mr_writer = csv.writer(mr_buf, lineterminator="\n")
            mr_writer.writerow(
                [
                    "record_kind",
                    "url_id",
                    "source_file",
                    "source_ref",
                    "raw_url",
                    "normalized_url",
                    "crawl_state",
                    "classification",
                    "warnings",
                    "suggested_repair",
                    "error_code",
                    "error_detail",
                ]
            )
            for item in sorted(malformed_review_items, key=lambda x: x["url_id"]):
                mr_writer.writerow(
                    [
                        "db_url",
                        item["url_id"],
                        "",
                        "",
                        item["raw_url"],
                        item["normalized_url"] or "",
                        item["crawl_state"],
                        item["decision"].classification.value,
                        "",
                        "",
                        item["error_code"] or "",
                        item["error_detail"] or "",
                    ]
                )
            sorted_issues = sorted(
                issues,
                key=lambda x: (x.source_file, x.source_ref, x.raw_url),
            )
            for issue in sorted_issues:
                mr_writer.writerow(
                    [
                        "recon_import_issue",
                        "",
                        issue.source_file,
                        issue.source_ref,
                        issue.raw_url,
                        "",
                        "",
                        "",
                        json.dumps(list(issue.warnings), separators=(",", ":")),
                        issue.suggested_repair or "",
                        "",
                        "",
                    ]
                )
            malformed_review_csv = mr_buf.getvalue()

            # 5. unfetched_candidates.csv (ascending url_id)
            uf_buf = io.StringIO()
            uf_writer = csv.writer(uf_buf, lineterminator="\n")
            uf_writer.writerow(
                [
                    "url_id",
                    "raw_url",
                    "normalized_url",
                    "crawl_state",
                    "fetch_count",
                ]
            )
            for item in unfetched_items:
                uf_writer.writerow(
                    [
                        item["url_id"],
                        item["raw_url"],
                        item["normalized_url"] or "",
                        item["crawl_state"],
                        item["fetch_count"],
                    ]
                )
            unfetched_candidates_csv = uf_buf.getvalue()

            # 6. provenance_completeness.csv (ascending url_id, missing provenance only)
            pc_buf = io.StringIO()
            pc_writer = csv.writer(pc_buf, lineterminator="\n")
            pc_writer.writerow(
                [
                    "url_id",
                    "raw_url",
                    "normalized_url",
                    "discovery_count",
                ]
            )
            for item in provenance_missing_items:
                pc_writer.writerow(
                    [
                        item["url_id"],
                        item["raw_url"],
                        item["normalized_url"] or "",
                        item["discovery_count"],
                    ]
                )
            provenance_completeness_csv = pc_buf.getvalue()

        return DiscoveryReportBundle(
            summary_json=summary_json,
            statuses_csv=statuses_csv,
            route_families_csv=route_families_csv,
            failures_csv=failures_csv,
            documents_csv=documents_csv,
            external_hosts_csv=external_hosts_csv,
            template_junk_candidates_csv=template_junk_candidates_csv,
            discovered_urls_csv=discovered_urls_csv,
            assets_csv=assets_csv,
            protected_services_csv=protected_services_csv,
            malformed_review_csv=malformed_review_csv,
            unfetched_candidates_csv=unfetched_candidates_csv,
            provenance_completeness_csv=provenance_completeness_csv,
        )

    def write_reports(
        self,
        output_dir: Path | str,
        *,
        include_gate3: bool | None = None,
        recon_review_issues: Sequence[ReconImportIssue] | None = None,
    ) -> ReportWriteResult:
        """Generate reports and write them to output_dir."""
        bundle = self.generate_reports(
            include_gate3=include_gate3,
            recon_review_issues=recon_review_issues,
        )
        return bundle.write_to(output_dir)


__all__ = ["DiscoveryReportGenerator"]

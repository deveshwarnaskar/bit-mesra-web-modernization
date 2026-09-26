"""Offline Gate 3 evidence consistency validator (CRAWL-017C).

Strictly read-only consistency validation of crawler SQLite database and Gate 3
report artifacts on disk before human evidence freeze review.
Zero database mutation, zero report mutation, zero network requests.
"""

from __future__ import annotations

import csv
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from bit_crawler.discovery.status import (
    GATE3_REPORT_FILES,
    _is_sqlite_busy_error,
)
from bit_crawler.registry.enums import CrawlState, UrlClassification

# Validation results
RESULT_PASS: Final[str] = "PASS"
RESULT_FAIL: Final[str] = "FAIL"
RESULT_DB_BUSY: Final[str] = "DB_BUSY"

# Failure codes
FAIL_QUEUE_NOT_EXHAUSTED: Final[str] = "QUEUE_NOT_EXHAUSTED"
FAIL_PROVENANCE_INCOMPLETE: Final[str] = "PROVENANCE_INCOMPLETE"
FAIL_INTERNAL_CLASSIFICATION_MISSING: Final[str] = "INTERNAL_CLASSIFICATION_MISSING"
FAIL_REPORT_SET_INCOMPLETE: Final[str] = "REPORT_SET_INCOMPLETE"
FAIL_REPORT_DB_MISMATCH: Final[str] = "REPORT_DB_MISMATCH"
FAIL_REPORT_SCHEMA_INVALID: Final[str] = "REPORT_SCHEMA_INVALID"
FAIL_ROUTE_FAMILY_INVENTORY_INVALID: Final[str] = "ROUTE_FAMILY_INVENTORY_INVALID"
FAIL_ANOMALY_INVENTORY_INCOMPLETE: Final[str] = "ANOMALY_INVENTORY_INCOMPLETE"
FAIL_PROTECTED_CONTENT_FETCHED: Final[str] = "PROTECTED_CONTENT_FETCHED"
FAIL_OUT_OF_SCOPE_CONTENT_FETCHED: Final[str] = "OUT_OF_SCOPE_CONTENT_FETCHED"

TOTAL_CHECKS: Final[int] = 9

PASS_MESSAGE: Final[str] = (
    "Mechanical Gate-3 evidence checks passed. "
    "Human evidence review is still required before Gate 3 may be closed or "
    "Gate 4 started."
)

# Expected CSV headers
CSV_HEADERS: Final[dict[str, list[str]]] = {
    "provenance_completeness.csv": [
        "url_id",
        "raw_url",
        "normalized_url",
        "discovery_count",
    ],
    "documents.csv": [
        "url_id",
        "raw_url",
        "normalized_url",
        "crawl_state",
        "http_status",
        "content_type",
    ],
    "assets.csv": [
        "url_id",
        "raw_url",
        "normalized_url",
        "crawl_state",
        "http_status",
        "content_type",
        "content_type_hint",
    ],
    "protected_services.csv": [
        "url_id",
        "raw_url",
        "normalized_url",
        "crawl_state",
        "http_status",
        "reasons",
    ],
    "template_junk_candidates.csv": [
        "url_id",
        "raw_url",
        "normalized_url",
        "route_family",
        "known_route_family",
        "crawl_state",
        "http_status",
        "reasons",
    ],
    "unfetched_candidates.csv": [
        "url_id",
        "raw_url",
        "normalized_url",
        "crawl_state",
        "fetch_count",
    ],
    "route_families.csv": [
        "route_family",
        "known_route_family",
        "count",
    ],
    "failures.csv": [
        "url_id",
        "raw_url",
        "normalized_url",
        "crawl_state",
        "http_status",
        "content_type",
        "error_code",
        "error_detail",
        "fetch_count",
    ],
    "malformed_review.csv": [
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
    ],
    "statuses.csv": [
        "crawl_state",
        "count",
    ],
    "discovered_urls.csv": [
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
    ],
    "external_hosts.csv": [
        "host",
        "classification",
        "count",
    ],
}


@dataclass(frozen=True)
class ValidationFailure:
    """A single validation failure with code and human-readable detail."""

    code: str
    message: str


@dataclass(frozen=True)
class Gate3ValidationResult:
    """Immutable data record summarizing Gate 3 validation outcome."""

    database_path: Path
    reports_dir: Path
    result: str
    checks_passed: int
    checks_failed: int
    failures: tuple[ValidationFailure, ...] = ()
    busy_message: str | None = None

    @property
    def failure_codes(self) -> tuple[str, ...]:
        """Return unique failure codes in deterministic encounter order."""
        seen: set[str] = set()
        codes: list[str] = []
        for f in self.failures:
            if f.code not in seen:
                seen.add(f.code)
                codes.append(f.code)
        return tuple(codes)

    @classmethod
    def busy(cls, db_path: Path, reports_dir: Path) -> Gate3ValidationResult:
        """Construct a DB_BUSY validation result."""
        return cls(
            database_path=db_path,
            reports_dir=reports_dir,
            result=RESULT_DB_BUSY,
            checks_passed=0,
            checks_failed=0,
            busy_message="database is busy; retry validation later.",
        )


def _format_id_sample(ids: list[int] | set[int]) -> str:
    """Format sample IDs capped at 10 items."""
    sorted_ids = sorted(ids)
    total = len(sorted_ids)
    sample = sorted_ids[:10]
    sample_str = ", ".join(str(i) for i in sample)
    if total > 10:
        return f"total {total} (first 10 IDs: {sample_str})"
    return f"total {total} (IDs: {sample_str})"


def _read_csv_header_and_rows(
    file_path: Path,
) -> tuple[list[str], list[list[str]]]:
    """Read CSV header and all data rows without modifying file."""
    with open(file_path, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration:
            return [], []
        data_rows = [row for row in reader if row]
    return header, data_rows


def validate_gate3_evidence(
    db_path: Path,
    reports_dir: Path,
) -> Gate3ValidationResult:
    """Perform read-only consistency validation of Gate 3 evidence.

    Opens SQLite in strictly read-only mode (mode=ro URI). Does not migrate,
    does not insert/update/delete, and does not mutate report files.
    Collects all mechanical check failures instead of failing fast.
    """
    if not db_path.exists():
        raise FileNotFoundError(f"Database file does not exist: {db_path}")
    if not db_path.is_file():
        raise ValueError(f"Database path is not a file: {db_path}")

    if not reports_dir.exists():
        raise FileNotFoundError(f"Reports directory does not exist: {reports_dir}")
    if not reports_dir.is_dir():
        raise ValueError(f"Reports path is not a directory: {reports_dir}")

    resolved = db_path.resolve()
    db_uri = f"file:{resolved.as_posix()}?mode=ro"

    try:
        conn = sqlite3.connect(db_uri, uri=True, autocommit=True)
    except Exception as exc:
        if _is_sqlite_busy_error(exc):
            return Gate3ValidationResult.busy(db_path, reports_dir)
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
                "cannot validate Gate 3 evidence without schema."
            )

        failures: list[ValidationFailure] = []
        checks_passed = 0

        # Helper count query
        def count_query(sql: str, params: tuple = ()) -> int:
            row = conn.execute(sql, params).fetchone()
            return int(row[0]) if row else 0

        # DB Statistics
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
        protected_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE classification = 'protected_service'"
        )
        template_junk_count = count_query(
            "SELECT COUNT(*) FROM urls "
            "WHERE classification = 'legacy_template_junk_candidate'"
        )
        provenance_missing_count = count_query(
            "SELECT COUNT(*) FROM urls WHERE id NOT IN "
            "(SELECT DISTINCT url_id FROM discoveries)"
        )
        remaining_work = pending + queued + fetching + failed_retryable

        # --- CHECK A: Queue stability ---
        check_a_failed = False
        if (
            remaining_work > 0
            or pending > 0
            or queued > 0
            or fetching > 0
            or failed_retryable > 0
        ):
            failures.append(
                ValidationFailure(
                    code=FAIL_QUEUE_NOT_EXHAUSTED,
                    message=(
                        f"Queue is not exhausted: remaining_work={remaining_work} "
                        f"(pending={pending}, queued={queued}, fetching={fetching}, "
                        f"failed_retryable={failed_retryable})"
                    ),
                )
            )
            check_a_failed = True
        if not check_a_failed:
            checks_passed += 1

        # --- CHECK B: Provenance completeness ---
        check_b_failed = False
        if provenance_missing_count > 0:
            failures.append(
                ValidationFailure(
                    code=FAIL_PROVENANCE_INCOMPLETE,
                    message=(
                        f"Database has {provenance_missing_count} URL(s) without "
                        "provenance in discoveries table."
                    ),
                )
            )
            check_b_failed = True

        pc_file = reports_dir / "provenance_completeness.csv"
        if pc_file.is_file():
            pc_header, pc_rows = _read_csv_header_and_rows(pc_file)
            expected_pc_header = CSV_HEADERS["provenance_completeness.csv"]
            if pc_header != expected_pc_header:
                failures.append(
                    ValidationFailure(
                        code=FAIL_REPORT_SCHEMA_INVALID,
                        message=(
                            "provenance_completeness.csv header malformed: "
                            f"expected {expected_pc_header}, got {pc_header}"
                        ),
                    )
                )
                check_b_failed = True
            elif len(pc_rows) != provenance_missing_count:
                failures.append(
                    ValidationFailure(
                        code=FAIL_REPORT_DB_MISMATCH,
                        message=(
                            "provenance_completeness.csv row count mismatch: "
                            f"report has {len(pc_rows)} rows, but DB has "
                            f"{provenance_missing_count}"
                        ),
                    )
                )
                check_b_failed = True
        if not check_b_failed:
            checks_passed += 1

        # --- CHECK C: Internal classification completeness ---
        check_c_failed = False
        unclassified_rows = conn.execute(
            "SELECT id FROM urls WHERE LOWER(host) = 'bitmesra.ac.in' "
            "AND (classification = 'unknown' OR normalized_url IS NULL "
            "OR TRIM(normalized_url) = '') "
            "ORDER BY id ASC"
        ).fetchall()
        if unclassified_rows:
            unclass_ids = [r[0] for r in unclassified_rows]
            failures.append(
                ValidationFailure(
                    code=FAIL_INTERNAL_CLASSIFICATION_MISSING,
                    message=(
                        "Internal bitmesra.ac.in URLs missing classification or "
                        f"normalized_url: {_format_id_sample(unclass_ids)}"
                    ),
                )
            )
            check_c_failed = True
        if not check_c_failed:
            checks_passed += 1

        # --- CHECK D: Required report set ---
        check_d_failed = False
        missing_reports: list[str] = []
        for name in sorted(GATE3_REPORT_FILES):
            if not (reports_dir / name).is_file():
                missing_reports.append(name)
        if missing_reports:
            failures.append(
                ValidationFailure(
                    code=FAIL_REPORT_SET_INCOMPLETE,
                    message=(
                        f"Missing {len(missing_reports)} required Gate 3 report "
                        f"file(s): {', '.join(missing_reports)}"
                    ),
                )
            )
            check_d_failed = True
        if not check_d_failed:
            checks_passed += 1

        # --- CHECK E: Core report/DB count consistency ---
        check_e_failed = False
        summary_file = reports_dir / "summary.json"
        if summary_file.is_file():
            try:
                summary_data = json.loads(summary_file.read_text(encoding="utf-8"))
            except Exception as exc:
                failures.append(
                    ValidationFailure(
                        code=FAIL_REPORT_SCHEMA_INVALID,
                        message=f"Failed to parse summary.json as valid JSON: {exc}",
                    )
                )
                check_e_failed = True
                summary_data = None

            if isinstance(summary_data, dict):
                # Verify total_urls
                sum_total = summary_data.get("total_urls")
                if sum_total != total_registered_urls:
                    failures.append(
                        ValidationFailure(
                            code=FAIL_REPORT_DB_MISMATCH,
                            message=(
                                "summary.json total_urls mismatch: "
                                f"summary={sum_total}, "
                                f"db={total_registered_urls}"
                            ),
                        )
                    )
                    check_e_failed = True

                # Crawl state counts
                sum_crawl_states = summary_data.get("crawl_state_counts", {})
                for state in CrawlState:
                    st_val = state.value
                    db_cnt = count_query(
                        "SELECT COUNT(*) FROM urls WHERE crawl_state = ?",
                        (st_val,),
                    )
                    sum_cnt = sum_crawl_states.get(st_val)
                    if sum_cnt != db_cnt:
                        failures.append(
                            ValidationFailure(
                                code=FAIL_REPORT_DB_MISMATCH,
                                message=(
                                    f"summary.json crawl_state_counts"
                                    f"[{st_val}] mismatch: "
                                    f"summary={sum_cnt}, db={db_cnt}"
                                ),
                            )
                        )
                        check_e_failed = True

                # Top-level or nested counts
                checks_to_verify = [
                    (
                        "fetched",
                        summary_data.get("fetched", sum_crawl_states.get("fetched")),
                        fetched,
                    ),
                    (
                        "failed_retryable",
                        summary_data.get(
                            "failed_retryable_count",
                            summary_data.get(
                                "failed_retryable",
                                sum_crawl_states.get("failed_retryable"),
                            ),
                        ),
                        failed_retryable,
                    ),
                    (
                        "failed_terminal",
                        summary_data.get(
                            "failed_terminal_count",
                            summary_data.get(
                                "failed_terminal",
                                sum_crawl_states.get("failed_terminal"),
                            ),
                        ),
                        failed_terminal,
                    ),
                    (
                        "review_required",
                        summary_data.get(
                            "review_required_count",
                            summary_data.get(
                                "review_required",
                                sum_crawl_states.get("review_required"),
                            ),
                        ),
                        review_required,
                    ),
                    (
                        "excluded",
                        summary_data.get("excluded", sum_crawl_states.get("excluded")),
                        excluded,
                    ),
                    (
                        "document_count",
                        summary_data.get(
                            "document_count",
                            summary_data.get("classification_counts", {}).get(
                                "document"
                            ),
                        ),
                        document_count,
                    ),
                    (
                        "asset_count",
                        summary_data.get(
                            "asset_count",
                            summary_data.get("classification_counts", {}).get("asset"),
                        ),
                        asset_count,
                    ),
                    (
                        "protected_service_count",
                        summary_data.get(
                            "protected_service_count",
                            summary_data.get(
                                "protected_count",
                                summary_data.get("classification_counts", {}).get(
                                    "protected_service"
                                ),
                            ),
                        ),
                        protected_count,
                    ),
                    (
                        "provenance_missing_count",
                        summary_data.get("provenance_missing_count"),
                        provenance_missing_count,
                    ),
                ]

                for name, s_val, d_val in checks_to_verify:
                    if s_val != d_val:
                        failures.append(
                            ValidationFailure(
                                code=FAIL_REPORT_DB_MISMATCH,
                                message=(
                                    f"summary.json {name} mismatch: "
                                    f"summary={s_val}, db={d_val}"
                                ),
                            )
                        )
                        check_e_failed = True

                # Classification counts for every classification in DB
                sum_classifications = summary_data.get("classification_counts", {})
                for cls_enum in UrlClassification:
                    cls_val = cls_enum.value
                    db_cls_cnt = count_query(
                        "SELECT COUNT(*) FROM urls WHERE classification = ?",
                        (cls_val,),
                    )
                    sum_cls_cnt = sum_classifications.get(cls_val, 0)
                    if db_cls_cnt > 0 or sum_cls_cnt > 0:
                        if sum_cls_cnt != db_cls_cnt:
                            failures.append(
                                ValidationFailure(
                                    code=FAIL_REPORT_DB_MISMATCH,
                                    message=(
                                        f"summary.json classification_counts"
                                        f"[{cls_val}] mismatch: "
                                        f"summary={sum_cls_cnt}, db={db_cls_cnt}"
                                    ),
                                )
                            )
                            check_e_failed = True
        else:
            check_e_failed = True
        if not check_e_failed:
            checks_passed += 1

        # --- CHECK F: Row-level inventory consistency ---
        check_f_failed = False
        csv_inventory_checks = [
            ("documents.csv", document_count, "document_count"),
            ("assets.csv", asset_count, "asset_count"),
            ("protected_services.csv", protected_count, "protected_count"),
            (
                "template_junk_candidates.csv",
                template_junk_count,
                "template_junk_count",
            ),
            ("unfetched_candidates.csv", remaining_work, "remaining_work"),
            (
                "provenance_completeness.csv",
                provenance_missing_count,
                "provenance_missing_count",
            ),
        ]

        for fname, expected_count, metric_name in csv_inventory_checks:
            fpath = reports_dir / fname
            if fpath.is_file():
                header, rows = _read_csv_header_and_rows(fpath)
                expected_hdr = CSV_HEADERS.get(fname, [])
                if header != expected_hdr:
                    failures.append(
                        ValidationFailure(
                            code=FAIL_REPORT_SCHEMA_INVALID,
                            message=(
                                f"{fname} header malformed: expected {expected_hdr}, "
                                f"got {header}"
                            ),
                        )
                    )
                    check_f_failed = True
                elif len(rows) != expected_count:
                    failures.append(
                        ValidationFailure(
                            code=FAIL_REPORT_DB_MISMATCH,
                            message=(
                                f"{fname} data row count mismatch: report has "
                                f"{len(rows)}, expected {expected_count} "
                                f"({metric_name})"
                            ),
                        )
                    )
                    check_f_failed = True
            else:
                check_f_failed = True
        if not check_f_failed:
            checks_passed += 1

        # --- CHECK G: Route-family inventory ---
        check_g_failed = False
        rf_path = reports_dir / "route_families.csv"
        if rf_path.is_file():
            rf_header, rf_rows = _read_csv_header_and_rows(rf_path)
            expected_rf_header = CSV_HEADERS["route_families.csv"]
            if rf_header != expected_rf_header:
                failures.append(
                    ValidationFailure(
                        code=FAIL_ROUTE_FAMILY_INVENTORY_INVALID,
                        message=(
                            f"route_families.csv header malformed: expected "
                            f"{expected_rf_header}, got {rf_header}"
                        ),
                    )
                )
                check_g_failed = True
            else:
                page_estate_count = count_query(
                    "SELECT COUNT(*) FROM urls WHERE classification = 'page'"
                )
                if page_estate_count > 0 and len(rf_rows) == 0:
                    failures.append(
                        ValidationFailure(
                            code=FAIL_ROUTE_FAMILY_INVENTORY_INVALID,
                            message=(
                                f"Discovered page estate has {page_estate_count} "
                                "page URL(s) but route_families.csv has 0 data rows."
                            ),
                        )
                    )
                    check_g_failed = True

                for row_idx, r in enumerate(rf_rows, start=1):
                    if len(r) < 3:
                        failures.append(
                            ValidationFailure(
                                code=FAIL_ROUTE_FAMILY_INVENTORY_INVALID,
                                message=(
                                    f"route_families.csv row {row_idx} malformed: {r}"
                                ),
                            )
                        )
                        check_g_failed = True
                        break
                    try:
                        c_val = int(r[2])
                        if c_val < 0:
                            raise ValueError("negative count")
                    except ValueError:
                        failures.append(
                            ValidationFailure(
                                code=FAIL_ROUTE_FAMILY_INVENTORY_INVALID,
                                message=(
                                    f"route_families.csv row {row_idx} count is not "
                                    f"a non-negative integer: {r[2]!r}"
                                ),
                            )
                        )
                        check_g_failed = True
                        break
        else:
            check_g_failed = True
        if not check_g_failed:
            checks_passed += 1

        # --- CHECK H: Failure/anomaly explicitness ---
        check_h_failed = False
        fail_path = reports_dir / "failures.csv"
        mr_path = reports_dir / "malformed_review.csv"

        fail_url_ids: set[int] = set()
        mr_url_ids: set[int] = set()

        if fail_path.is_file():
            fail_hdr, fail_rows = _read_csv_header_and_rows(fail_path)
            expected_fail_hdr = CSV_HEADERS["failures.csv"]
            if fail_hdr != expected_fail_hdr:
                failures.append(
                    ValidationFailure(
                        code=FAIL_REPORT_SCHEMA_INVALID,
                        message=(
                            f"failures.csv header malformed: expected "
                            f"{expected_fail_hdr}, got {fail_hdr}"
                        ),
                    )
                )
                check_h_failed = True
            else:
                for row_idx, r in enumerate(fail_rows, start=1):
                    try:
                        fail_url_ids.add(int(r[0]))
                    except (ValueError, IndexError):
                        failures.append(
                            ValidationFailure(
                                code=FAIL_REPORT_SCHEMA_INVALID,
                                message=(
                                    f"failures.csv row {row_idx} has invalid "
                                    f"url_id: {r}"
                                ),
                            )
                        )
                        check_h_failed = True
                        break
        else:
            check_h_failed = True

        if mr_path.is_file():
            mr_hdr, mr_rows = _read_csv_header_and_rows(mr_path)
            expected_mr_hdr = CSV_HEADERS["malformed_review.csv"]
            if mr_hdr != expected_mr_hdr:
                failures.append(
                    ValidationFailure(
                        code=FAIL_REPORT_SCHEMA_INVALID,
                        message=(
                            f"malformed_review.csv header malformed: expected "
                            f"{expected_mr_hdr}, got {mr_hdr}"
                        ),
                    )
                )
                check_h_failed = True
            else:
                for row_idx, r in enumerate(mr_rows, start=1):
                    if len(r) > 1 and r[1].strip():
                        try:
                            mr_url_ids.add(int(r[1]))
                        except ValueError:
                            failures.append(
                                ValidationFailure(
                                    code=FAIL_REPORT_SCHEMA_INVALID,
                                    message=(
                                        f"malformed_review.csv row {row_idx} "
                                        f"has invalid url_id: {r}"
                                    ),
                                )
                            )
                            check_h_failed = True
                            break
        else:
            check_h_failed = True

        # DB URL IDs that must be in failures.csv
        db_failures = conn.execute(
            "SELECT id FROM urls WHERE crawl_state IN "
            "('failed_retryable', 'failed_terminal', 'review_required') "
            "ORDER BY id ASC"
        ).fetchall()
        db_failure_ids = {r[0] for r in db_failures}
        missing_from_failures = db_failure_ids - fail_url_ids
        if missing_from_failures:
            failures.append(
                ValidationFailure(
                    code=FAIL_ANOMALY_INVENTORY_INCOMPLETE,
                    message=(
                        f"failures.csv missing DB failure/review URLs: "
                        f"{_format_id_sample(missing_from_failures)}"
                    ),
                )
            )
            check_h_failed = True

        # DB URL IDs in review_required must appear in failures or malformed_review
        db_review = conn.execute(
            "SELECT id FROM urls WHERE crawl_state = 'review_required' ORDER BY id ASC"
        ).fetchall()
        db_review_ids = {r[0] for r in db_review}
        missing_from_review = {
            uid
            for uid in db_review_ids
            if uid not in fail_url_ids and uid not in mr_url_ids
        }
        if missing_from_review:
            failures.append(
                ValidationFailure(
                    code=FAIL_ANOMALY_INVENTORY_INCOMPLETE,
                    message=(
                        "review_required URLs missing from both failures.csv "
                        f"and malformed_review.csv: "
                        f"{_format_id_sample(missing_from_review)}"
                    ),
                )
            )
            check_h_failed = True

        if not check_h_failed:
            checks_passed += 1

        # --- CHECK I: Protected/private crawl safety ---
        check_i_failed = False
        fetched_protected = conn.execute(
            "SELECT id FROM urls WHERE classification = 'protected_service' "
            "AND (fetch_count > 0 OR crawl_state = 'fetched') "
            "ORDER BY id ASC"
        ).fetchall()
        if fetched_protected:
            prot_ids = [r[0] for r in fetched_protected]
            failures.append(
                ValidationFailure(
                    code=FAIL_PROTECTED_CONTENT_FETCHED,
                    message=(
                        f"Protected service URLs were fetched or have "
                        f"fetch_count > 0: {_format_id_sample(prot_ids)}"
                    ),
                )
            )
            check_i_failed = True

        fetched_out_of_scope = conn.execute(
            "SELECT id FROM urls "
            "WHERE LOWER(host) != 'bitmesra.ac.in' AND fetch_count > 0 "
            "ORDER BY id ASC"
        ).fetchall()
        if fetched_out_of_scope:
            oos_ids = [r[0] for r in fetched_out_of_scope]
            failures.append(
                ValidationFailure(
                    code=FAIL_OUT_OF_SCOPE_CONTENT_FETCHED,
                    message=(
                        f"Out-of-scope URLs were fetched (fetch_count > 0): "
                        f"{_format_id_sample(oos_ids)}"
                    ),
                )
            )
            check_i_failed = True

        if not check_i_failed:
            checks_passed += 1

    except Exception as exc:
        if _is_sqlite_busy_error(exc):
            return Gate3ValidationResult.busy(db_path, reports_dir)
        raise
    finally:
        conn.close()

    result_status = RESULT_PASS if len(failures) == 0 else RESULT_FAIL
    checks_failed = TOTAL_CHECKS - checks_passed

    return Gate3ValidationResult(
        database_path=db_path,
        reports_dir=reports_dir,
        result=result_status,
        checks_passed=checks_passed,
        checks_failed=checks_failed,
        failures=tuple(failures),
    )


def format_gate3_validation(result: Gate3ValidationResult) -> str:
    """Format Gate3ValidationResult into deterministic human-readable text."""
    banner = (
        "============================================================\n"
        "BIT MESRA CRAWLER \u2014 GATE 3 EVIDENCE VALIDATION\n"
        "============================================================\n"
    )

    if result.result == RESULT_DB_BUSY:
        msg = result.busy_message or "database is busy; retry validation later."
        body = (
            f"database: {result.database_path}\n"
            f"reports: {result.reports_dir}\n"
            f"result: {result.result}\n"
            "human review still required: yes\n"
            f"checks passed: 0/{TOTAL_CHECKS}\n"
            "checks failed: 0\n"
            "failure codes: none\n"
            f"message: {msg}\n"
        )
        footer = "============================================================\n"
        return f"{banner}{body}{footer}"

    codes = result.failure_codes
    failure_codes_str = ", ".join(codes) if codes else "none"

    body = (
        f"database: {result.database_path}\n"
        f"reports: {result.reports_dir}\n"
        f"result: {result.result}\n"
        "human review still required: yes\n"
        f"checks passed: {result.checks_passed}/{TOTAL_CHECKS}\n"
        f"checks failed: {result.checks_failed}\n"
        f"failure codes: {failure_codes_str}\n"
    )

    if result.result == RESULT_PASS:
        details = f"\n{PASS_MESSAGE}\n"
    else:
        details_list = ["\nFailures:"]
        for f in result.failures:
            details_list.append(f"- [{f.code}] {f.message}")
        details = "\n".join(details_list) + "\n"

    footer = "============================================================\n"
    return f"{banner}{body}{details}{footer}"


__all__ = [
    "CSV_HEADERS",
    "FAIL_ANOMALY_INVENTORY_INCOMPLETE",
    "FAIL_INTERNAL_CLASSIFICATION_MISSING",
    "FAIL_OUT_OF_SCOPE_CONTENT_FETCHED",
    "FAIL_PROTECTED_CONTENT_FETCHED",
    "FAIL_PROVENANCE_INCOMPLETE",
    "FAIL_QUEUE_NOT_EXHAUSTED",
    "FAIL_REPORT_DB_MISMATCH",
    "FAIL_REPORT_SCHEMA_INVALID",
    "FAIL_REPORT_SET_INCOMPLETE",
    "FAIL_ROUTE_FAMILY_INVENTORY_INVALID",
    "Gate3ValidationResult",
    "PASS_MESSAGE",
    "RESULT_DB_BUSY",
    "RESULT_FAIL",
    "RESULT_PASS",
    "TOTAL_CHECKS",
    "ValidationFailure",
    "format_gate3_validation",
    "validate_gate3_evidence",
]

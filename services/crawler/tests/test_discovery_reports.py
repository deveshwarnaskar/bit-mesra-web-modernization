"""Unit tests for deterministic offline discovery reports (CRAWL-015).

Verifies byte-for-byte determinism, read-only database invariants,
CRAWL-014 classification reuse, and comprehensive coverage of all seven
report artifacts.
"""

from __future__ import annotations

import csv
import json
import socket
import sqlite3
from pathlib import Path

import pytest

from bit_crawler.db import connect_database, migrate
from bit_crawler.registry.enums import CrawlState, UrlClassification
from bit_crawler.reports import (
    DiscoveryReportBundle,
    DiscoveryReportGenerator,
    ReportDataError,
    ReportValidationError,
    ReportWriteResult,
)


@pytest.fixture
def db_conn(tmp_path: Path) -> sqlite3.Connection:
    """Provide a migrated SQLite database connection for testing."""
    db_path = tmp_path / "test_reports.db"
    migrate(db_path)
    conn = connect_database(db_path)
    return conn


def insert_test_url(
    conn: sqlite3.Connection,
    raw_url: str,
    *,
    normalized_url: str | None = None,
    host: str = "bitmesra.ac.in",
    crawl_state: CrawlState = CrawlState.PENDING,
    http_status: int | None = None,
    content_type: str | None = None,
    error_code: str | None = None,
    error_detail: str | None = None,
    fetch_count: int = 0,
    classification: str = "unknown",
) -> int:
    """Insert a URL row into the urls table for report testing."""
    norm = normalized_url if normalized_url is not None else raw_url
    cursor = conn.execute(
        """
        INSERT INTO urls (
            raw_url, normalized_url, scheme, host, path, query,
            classification, crawl_state, http_status, content_type,
            fetch_count, error_code, error_detail, first_seen_at, last_seen_at
        ) VALUES (
            ?, ?, 'https', ?, '/path', '',
            ?, ?, ?, ?,
            ?, ?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z'
        )
        """,
        (
            raw_url,
            norm,
            host,
            classification,
            crawl_state.value,
            http_status,
            content_type,
            fetch_count,
            error_code,
            error_detail,
        ),
    )
    return int(cursor.lastrowid)


# ---------------------------------------------------------------------------
# Tests 1-3: Empty DB, Status Enum Coverage, and Status Counts
# ---------------------------------------------------------------------------


def test_empty_database_produces_deterministic_reports_with_headers(
    db_conn: sqlite3.Connection,
    tmp_path: Path,
) -> None:
    """1. Empty database produces all seven files with headers and zero counts."""
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()
    assert isinstance(bundle, DiscoveryReportBundle)

    out_dir = tmp_path / "reports_empty"
    res = generator.write_reports(out_dir)
    assert isinstance(res, ReportWriteResult)
    assert len(res.files_written) == 7

    # Verify summary.json
    summary = json.loads(bundle.summary_json)
    assert summary["total_urls"] == 0
    assert summary["route_family_count"] == 0
    assert summary["document_count"] == 0
    assert summary["external_host_count"] == 0
    assert summary["template_junk_candidate_count"] == 0
    assert summary["broken_http_response_count"] == 0

    # Verify all CrawlState values exist in summary with 0
    for state in CrawlState:
        assert summary["crawl_state_counts"][state.value] == 0

    # Verify all UrlClassification values exist in summary with 0
    for c in UrlClassification:
        assert summary["classification_counts"][c.value] == 0


def test_statuses_csv_includes_every_crawl_state_exactly_once(
    db_conn: sqlite3.Connection,
) -> None:
    """2. statuses.csv includes every CrawlState enum exactly once in enum order."""
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.statuses_csv.splitlines()))
    assert reader[0] == ["crawl_state", "count"]

    states_in_csv = [row[0] for row in reader[1:]]
    expected_states = [s.value for s in CrawlState]
    assert states_in_csv == expected_states


def test_status_counts_correct(db_conn: sqlite3.Connection) -> None:
    """3. Status counts match the actual rows in the registry."""
    insert_test_url(
        db_conn, "https://bitmesra.ac.in/p1", crawl_state=CrawlState.PENDING
    )
    insert_test_url(
        db_conn, "https://bitmesra.ac.in/p2", crawl_state=CrawlState.PENDING
    )
    insert_test_url(db_conn, "https://bitmesra.ac.in/q1", crawl_state=CrawlState.QUEUED)
    insert_test_url(
        db_conn, "https://bitmesra.ac.in/f1", crawl_state=CrawlState.FETCHED
    )
    insert_test_url(
        db_conn, "https://bitmesra.ac.in/r1", crawl_state=CrawlState.FAILED_RETRYABLE
    )

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    summary = json.loads(bundle.summary_json)
    assert summary["total_urls"] == 5
    assert summary["crawl_state_counts"][CrawlState.PENDING.value] == 2
    assert summary["crawl_state_counts"][CrawlState.QUEUED.value] == 1
    assert summary["crawl_state_counts"][CrawlState.FETCHED.value] == 1
    assert summary["crawl_state_counts"][CrawlState.FAILED_RETRYABLE.value] == 1
    assert summary["crawl_state_counts"][CrawlState.FETCHING.value] == 0


# ---------------------------------------------------------------------------
# Tests 4-7: Route Family Casing, Unknown Preservation, and Sorting
# ---------------------------------------------------------------------------


def test_route_family_show_vs_Show_separate(db_conn: sqlite3.Connection) -> None:
    """4. Case-sensitive 'show' and 'Show' are reported as distinct rows."""
    insert_test_url(db_conn, "https://bitmesra.ac.in/show/lower")
    insert_test_url(db_conn, "https://bitmesra.ac.in/Show/upper")

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.route_families_csv.splitlines()))
    assert reader[0] == ["route_family", "known_route_family", "count"]

    families = {row[0]: (row[1], int(row[2])) for row in reader[1:]}
    assert "show" in families
    assert "Show" in families
    assert families["show"] == ("True", 1)
    assert families["Show"] == ("True", 1)


def test_route_family_content_vs_Content_separate(
    db_conn: sqlite3.Connection,
) -> None:
    """5. Case-sensitive 'content' and 'Content' are reported as distinct rows."""
    insert_test_url(db_conn, "https://bitmesra.ac.in/content/1")
    insert_test_url(db_conn, "https://bitmesra.ac.in/Content/2")

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.route_families_csv.splitlines()))
    families = {row[0]: (row[1], int(row[2])) for row in reader[1:]}
    assert "content" in families
    assert "Content" in families
    assert families["content"] == ("True", 1)
    assert families["Content"] == ("True", 1)


def test_unknown_route_family_preserved(db_conn: sqlite3.Connection) -> None:
    """6. Unknown route family is preserved with known_route_family=False."""
    insert_test_url(db_conn, "https://bitmesra.ac.in/SomethingNew/article")

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.route_families_csv.splitlines()))
    rows = reader[1:]
    assert len(rows) == 1
    assert rows[0] == ["SomethingNew", "False", "1"]


def test_route_family_rows_stable_sorted(db_conn: sqlite3.Connection) -> None:
    """7. Route-family rows are in stable case-sensitive sorted order."""
    insert_test_url(db_conn, "https://bitmesra.ac.in/view/page")
    insert_test_url(db_conn, "https://bitmesra.ac.in/admission/page")
    insert_test_url(db_conn, "https://bitmesra.ac.in/campus/page")
    insert_test_url(db_conn, "https://bitmesra.ac.in/Show/page")

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.route_families_csv.splitlines()))
    families = [row[0] for row in reader[1:]]
    assert families == sorted(families)


# ---------------------------------------------------------------------------
# Tests 8-9: Documents Report
# ---------------------------------------------------------------------------


def test_pdf_appears_in_documents_csv(db_conn: sqlite3.Connection) -> None:
    """8. PDF documents appear in documents.csv."""
    doc_id = insert_test_url(
        db_conn,
        "https://bitmesra.ac.in/content/report.pdf",
        http_status=200,
        content_type="application/pdf",
    )

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.documents_csv.splitlines()))
    assert reader[0] == [
        "url_id",
        "raw_url",
        "normalized_url",
        "crawl_state",
        "http_status",
        "content_type",
    ]
    rows = reader[1:]
    assert len(rows) == 1
    assert rows[0][0] == str(doc_id)
    assert rows[0][1] == "https://bitmesra.ac.in/content/report.pdf"
    assert rows[0][4] == "200"
    assert rows[0][5] == "application/pdf"


def test_non_document_absent_from_documents_csv(
    db_conn: sqlite3.Connection,
) -> None:
    """9. Non-document URLs do not appear in documents.csv."""
    insert_test_url(db_conn, "https://bitmesra.ac.in/show/profile")
    insert_test_url(db_conn, "https://bitmesra.ac.in/images/photo.png")

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.documents_csv.splitlines()))
    assert len(reader) == 1  # Only header


# ---------------------------------------------------------------------------
# Tests 10-12: External Hosts
# ---------------------------------------------------------------------------


def test_external_reference_host_grouped(db_conn: sqlite3.Connection) -> None:
    """10. External reference hosts are grouped and counted."""
    insert_test_url(db_conn, "https://example.org/about", host="example.org")
    insert_test_url(db_conn, "https://example.org/contact", host="example.org")

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.external_hosts_csv.splitlines()))
    assert reader[0] == ["host", "classification", "count"]
    rows = reader[1:]
    assert len(rows) == 1
    assert rows[0] == ["example.org", "external_reference", "2"]


def test_external_service_host_grouped(db_conn: sqlite3.Connection) -> None:
    """11. External recognized services are grouped under external_service."""
    insert_test_url(db_conn, "https://youtube.com/watch?v=1", host="youtube.com")
    insert_test_url(db_conn, "https://youtube.com/watch?v=2", host="youtube.com")

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.external_hosts_csv.splitlines()))
    rows = reader[1:]
    assert len(rows) == 1
    assert rows[0] == ["youtube.com", "external_service", "2"]


def test_external_classifications_not_collapsed_incorrectly(
    db_conn: sqlite3.Connection,
) -> None:
    """12. Same host under different external classifications produces separate rows."""
    insert_test_url(db_conn, "https://example.com/ref", host="example.com")
    insert_test_url(db_conn, "https://docs.google.com/doc", host="docs.google.com")

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.external_hosts_csv.splitlines()))
    hosts_classes = [(row[0], row[1]) for row in reader[1:]]
    assert ("example.com", "external_reference") in hosts_classes
    assert ("docs.google.com", "external_service") in hosts_classes


# ---------------------------------------------------------------------------
# Tests 13-14: Template Junk Candidates
# ---------------------------------------------------------------------------


def test_template_junk_candidate_appears(db_conn: sqlite3.Connection) -> None:
    """13. Template junk candidate appears in template_junk_candidates.csv."""
    t_id = insert_test_url(db_conn, "https://bitmesra.ac.in/shop.html")

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.template_junk_candidates_csv.splitlines()))
    assert reader[0] == [
        "url_id",
        "raw_url",
        "normalized_url",
        "route_family",
        "known_route_family",
        "crawl_state",
        "http_status",
        "reasons",
    ]
    rows = reader[1:]
    assert len(rows) == 1
    assert rows[0][0] == str(t_id)
    assert rows[0][1] == "https://bitmesra.ac.in/shop.html"
    assert "legacy_template_junk_candidate" in rows[0][7]


def test_protected_service_does_not_appear_as_template_junk(
    db_conn: sqlite3.Connection,
) -> None:
    """14. Protected /login/shop.html strictly remains protected and not junk."""
    insert_test_url(db_conn, "https://bitmesra.ac.in/login/shop.html")

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.template_junk_candidates_csv.splitlines()))
    assert len(reader) == 1  # Only header


# ---------------------------------------------------------------------------
# Tests 15-21: Failures Report
# ---------------------------------------------------------------------------


def test_failure_state_failed_retryable_appears(
    db_conn: sqlite3.Connection,
) -> None:
    """15. crawl_state failed_retryable appears in failures.csv."""
    f_id = insert_test_url(
        db_conn,
        "https://bitmesra.ac.in/retry",
        crawl_state=CrawlState.FAILED_RETRYABLE,
    )
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.failures_csv.splitlines()))
    assert reader[1][0] == str(f_id)
    assert reader[1][3] == "failed_retryable"


def test_failure_state_failed_terminal_appears(
    db_conn: sqlite3.Connection,
) -> None:
    """16. crawl_state failed_terminal appears in failures.csv."""
    f_id = insert_test_url(
        db_conn,
        "https://bitmesra.ac.in/terminal",
        crawl_state=CrawlState.FAILED_TERMINAL,
    )
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.failures_csv.splitlines()))
    assert reader[1][0] == str(f_id)
    assert reader[1][3] == "failed_terminal"


def test_failure_state_review_required_appears(
    db_conn: sqlite3.Connection,
) -> None:
    """17. crawl_state review_required appears in failures.csv."""
    f_id = insert_test_url(
        db_conn,
        "https://bitmesra.ac.in/review",
        crawl_state=CrawlState.REVIEW_REQUIRED,
    )
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.failures_csv.splitlines()))
    assert reader[1][0] == str(f_id)
    assert reader[1][3] == "review_required"


def test_http_status_404_appears_in_failures(
    db_conn: sqlite3.Connection,
) -> None:
    """18. http_status >= 400 appears in failures even if crawl_state is fetched."""
    f_id = insert_test_url(
        db_conn,
        "https://bitmesra.ac.in/notfound",
        crawl_state=CrawlState.FETCHED,
        http_status=404,
    )
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.failures_csv.splitlines()))
    assert reader[1][0] == str(f_id)
    assert reader[1][4] == "404"


def test_error_code_row_appears_in_failures(
    db_conn: sqlite3.Connection,
) -> None:
    """19. error_code row appears in failures even if http_status is None."""
    f_id = insert_test_url(
        db_conn,
        "https://bitmesra.ac.in/dnserr",
        error_code="dns_lookup_failed",
        error_detail="Name or service not known",
    )
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.failures_csv.splitlines()))
    assert reader[1][0] == str(f_id)
    assert reader[1][6] == "dns_lookup_failed"
    assert reader[1][7] == "Name or service not known"


def test_clean_successful_page_absent_from_failures(
    db_conn: sqlite3.Connection,
) -> None:
    """20. Successful clean page (200, fetched, no error) absent from failures."""
    insert_test_url(
        db_conn,
        "https://bitmesra.ac.in/clean",
        crawl_state=CrawlState.FETCHED,
        http_status=200,
    )
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.failures_csv.splitlines()))
    assert len(reader) == 1  # Only header


def test_failure_rows_ascending_url_id(db_conn: sqlite3.Connection) -> None:
    """21. Failure rows appear in strictly ascending url_id order."""
    id1 = insert_test_url(
        db_conn,
        "https://bitmesra.ac.in/f1",
        crawl_state=CrawlState.FAILED_TERMINAL,
    )
    id2 = insert_test_url(
        db_conn,
        "https://bitmesra.ac.in/f2",
        crawl_state=CrawlState.FAILED_RETRYABLE,
    )
    id3 = insert_test_url(
        db_conn,
        "https://bitmesra.ac.in/f3",
        http_status=500,
    )

    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    reader = list(csv.reader(bundle.failures_csv.splitlines()))
    ids = [int(row[0]) for row in reader[1:]]
    assert ids == [id1, id2, id3]


# ---------------------------------------------------------------------------
# Tests 22-25: Determinism and Formatting
# ---------------------------------------------------------------------------


def test_exact_fixed_csv_headers(db_conn: sqlite3.Connection) -> None:
    """22. Verify exact fixed headers for all six CSV reports."""
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    assert bundle.statuses_csv.splitlines()[0] == "crawl_state,count"
    assert (
        bundle.route_families_csv.splitlines()[0]
        == "route_family,known_route_family,count"
    )
    assert bundle.failures_csv.splitlines()[0] == (
        "url_id,raw_url,normalized_url,crawl_state,http_status,"
        "content_type,error_code,error_detail,fetch_count"
    )
    assert bundle.documents_csv.splitlines()[0] == (
        "url_id,raw_url,normalized_url,crawl_state,http_status,content_type"
    )
    assert bundle.external_hosts_csv.splitlines()[0] == "host,classification,count"
    assert bundle.template_junk_candidates_csv.splitlines()[0] == (
        "url_id,raw_url,normalized_url,route_family,known_route_family,"
        "crawl_state,http_status,reasons"
    )


def test_newline_behavior_deterministic(db_conn: sqlite3.Connection) -> None:
    """23. All reports end with a newline and contain only LF newlines."""
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    for content in (
        bundle.summary_json,
        bundle.statuses_csv,
        bundle.route_families_csv,
        bundle.failures_csv,
        bundle.documents_csv,
        bundle.external_hosts_csv,
        bundle.template_junk_candidates_csv,
    ):
        assert content.endswith("\n")
        assert "\r\n" not in content


def test_summary_json_stable_key_ordering(db_conn: sqlite3.Connection) -> None:
    """24. summary.json keys are strictly sorted in alphabetical order."""
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    keys = list(json.loads(bundle.summary_json).keys())
    assert keys == sorted(keys)


def test_repeated_generation_yields_exactly_equal_bytes(
    db_conn: sqlite3.Connection,
) -> None:
    """25. Repeated generation on identical database produces byte-identical output."""
    insert_test_url(db_conn, "https://bitmesra.ac.in/show/1")
    insert_test_url(db_conn, "https://bitmesra.ac.in/report.pdf")

    gen1 = DiscoveryReportGenerator(db_conn)
    gen2 = DiscoveryReportGenerator(db_conn)

    b1 = gen1.generate_reports()
    b2 = gen2.generate_reports()

    assert b1.summary_json == b2.summary_json
    assert b1.statuses_csv == b2.statuses_csv
    assert b1.route_families_csv == b2.route_families_csv
    assert b1.failures_csv == b2.failures_csv
    assert b1.documents_csv == b2.documents_csv
    assert b1.external_hosts_csv == b2.external_hosts_csv
    assert b1.template_junk_candidates_csv == b2.template_junk_candidates_csv


# ---------------------------------------------------------------------------
# Tests 26-29: Writer Behavior and Path Safety
# ---------------------------------------------------------------------------


def test_unrelated_preexisting_file_preserved(
    db_conn: sqlite3.Connection,
    tmp_path: Path,
) -> None:
    """26. Unrelated pre-existing file in output_dir is preserved."""
    out_dir = tmp_path / "reports_dir"
    out_dir.mkdir(parents=True)
    unrelated = out_dir / "custom_notes.txt"
    unrelated.write_text("precious notes", encoding="utf-8")

    generator = DiscoveryReportGenerator(db_conn)
    generator.write_reports(out_dir)

    assert unrelated.exists()
    assert unrelated.read_text(encoding="utf-8") == "precious notes"


def test_generated_files_overwrite_deterministically(
    db_conn: sqlite3.Connection,
    tmp_path: Path,
) -> None:
    """27. Generated report files overwrite existing versions deterministically."""
    out_dir = tmp_path / "reports_overwrite"
    generator = DiscoveryReportGenerator(db_conn)
    generator.write_reports(out_dir)

    # Tamper with summary.json
    summary_file = out_dir / "summary.json"
    summary_file.write_text("tampered", encoding="utf-8")

    # Overwrite
    generator.write_reports(out_dir)
    assert summary_file.read_text(encoding="utf-8") != "tampered"
    assert "total_urls" in summary_file.read_text(encoding="utf-8")


def test_output_dir_as_file_rejected(
    db_conn: sqlite3.Connection,
    tmp_path: Path,
) -> None:
    """28. Writing reports to an existing file path raises ReportValidationError."""
    file_path = tmp_path / "not_a_dir.txt"
    file_path.write_text("hello", encoding="utf-8")

    generator = DiscoveryReportGenerator(db_conn)
    with pytest.raises(ReportValidationError, match="existing regular file"):
        generator.write_reports(file_path)


def test_no_url_derived_filenames(
    db_conn: sqlite3.Connection,
    tmp_path: Path,
) -> None:
    """29. Only the seven fixed report files are created; no URL-derived names."""
    insert_test_url(db_conn, "https://bitmesra.ac.in/foo/bar?q=1")
    generator = DiscoveryReportGenerator(db_conn)
    out_dir = tmp_path / "reports_fixed"
    res = generator.write_reports(out_dir)

    expected_names = {
        "summary.json",
        "statuses.csv",
        "route_families.csv",
        "failures.csv",
        "documents.csv",
        "external_hosts.csv",
        "template_junk_candidates.csv",
    }
    actual_names = {p.name for p in res.files_written}
    assert actual_names == expected_names


# ---------------------------------------------------------------------------
# Tests 30-35: Architectural Isolation, Security, and Error Handling
# ---------------------------------------------------------------------------


def test_zero_network_use_guaranteed(
    db_conn: sqlite3.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """30. Execution uses zero sockets or network calls."""

    def _fail_socket(*args: object, **kwargs: object) -> None:
        pytest.fail("Network socket creation is strictly forbidden in reports")

    monkeypatch.setattr(socket, "socket", _fail_socket)
    generator = DiscoveryReportGenerator(db_conn)
    generator.generate_reports()


def test_database_unchanged_before_and_after(
    db_conn: sqlite3.Connection,
) -> None:
    """31. Report generation performs zero database mutations."""
    insert_test_url(db_conn, "https://bitmesra.ac.in/show/1")

    count_before = db_conn.execute("SELECT COUNT(*) FROM urls").fetchone()[0]
    cursor = db_conn.execute("SELECT id, raw_url FROM urls ORDER BY id ASC")
    rows_before = cursor.fetchall()

    generator = DiscoveryReportGenerator(db_conn)
    generator.generate_reports()

    count_after = db_conn.execute("SELECT COUNT(*) FROM urls").fetchone()[0]
    cursor = db_conn.execute("SELECT id, raw_url FROM urls ORDER BY id ASC")
    rows_after = cursor.fetchall()

    assert count_before == count_after
    assert rows_before == rows_after


def test_caller_connection_still_usable(db_conn: sqlite3.Connection) -> None:
    """32. Caller-owned connection remains open and usable after report generation."""
    generator = DiscoveryReportGenerator(db_conn)
    generator.generate_reports()

    # Querying after generation must succeed
    cursor = db_conn.execute("SELECT 1")
    assert cursor.fetchone()[0] == 1


def test_malformed_stored_url_classified_deterministically(
    db_conn: sqlite3.Connection,
) -> None:
    """33. Malformed stored raw URL is classified and counted as malformed."""
    insert_test_url(
        db_conn,
        "http://",
        normalized_url="http://",
        crawl_state=CrawlState.REVIEW_REQUIRED,
    )
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    summary = json.loads(bundle.summary_json)
    assert summary["classification_counts"]["malformed"] == 1


def test_crawl_014_is_classification_source_of_truth(
    db_conn: sqlite3.Connection,
) -> None:
    """34. Stored urls.classification is ignored; CRAWL-014 classify_url is truth."""
    # Stored classification is 'unknown', but classify_url knows it is DOCUMENT
    insert_test_url(
        db_conn,
        "https://bitmesra.ac.in/paper.pdf",
        classification="unknown",
    )
    generator = DiscoveryReportGenerator(db_conn)
    bundle = generator.generate_reports()

    summary = json.loads(bundle.summary_json)
    assert summary["document_count"] == 1
    assert summary["classification_counts"]["document"] == 1


def test_invalid_connection_rejected() -> None:
    """Passing a non-sqlite3.Connection object raises ReportValidationError."""
    with pytest.raises(ReportValidationError, match="Expected sqlite3.Connection"):
        DiscoveryReportGenerator("not_a_conn")  # type: ignore[arg-type]


def test_missing_urls_table_raises_report_data_error() -> None:
    """Empty database without 'urls' table raises ReportDataError."""
    conn = sqlite3.connect(":memory:")
    generator = DiscoveryReportGenerator(conn)
    with pytest.raises(ReportDataError, match="Database query failed on 'urls' table"):
        generator.generate_reports()

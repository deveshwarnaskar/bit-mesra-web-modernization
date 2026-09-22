"""Deterministic tests for the offline recon seed importer (CRAWL-006).

Every import runs against a freshly migrated temporary SQLite database and a
synthetic evidence folder built in ``tmp_path``; tests never depend on the
large repository recon files. CSV ``source_ref`` line numbering follows the
convention that the header row is line 1, so the first data row is line 2.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bit_crawler import recon as recon_package
from bit_crawler.db import connect_database, migrate
from bit_crawler.recon import (
    ReconEvidenceFormatError,
    ReconEvidenceMissingError,
    ReconImportError,
    import_recon_seeds,
)
from bit_crawler.registry import (
    CrawlState,
    DiscoveryRecord,
    DiscoverySourceType,
    RegistryRepository,
    UrlClassification,
)

OBSERVED_AT = datetime(2026, 9, 22, 10, 30, 0, tzinfo=UTC)
REQUIRED_FILES = (
    "sitemap.xml",
    "list_mode_export.csv",
    "internal_all.csv",
    "external_all.csv",
    "all_outlinks.csv",
)
URLSET_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
SIMPLEST_SITEMAP = (
    f'<?xml version="1.0" encoding="UTF-8"?>'
    f'<urlset xmlns="{URLSET_NS}">'
    "<url><loc>https://bitmesra.ac.in/</loc></url>"
    "</urlset>"
)
SIMPLEST_OUTLINKS = (
    "Source,Destination\nhttps://bitmesra.ac.in/,https://bitmesra.ac.in/a\n"
)
EMPTY_URLSET = (
    f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="{URLSET_NS}"></urlset>'
)
HEADER_ONLY_OUTLINKS = "Source,Destination\n"


@pytest.fixture
def repository(tmp_path: Path) -> tuple[RegistryRepository, sqlite3.Connection]:
    database = tmp_path / "registry.db"
    migrate(database)
    connection = connect_database(database)
    try:
        yield RegistryRepository(connection), connection
    finally:
        connection.close()


def build_evidence(
    tmp_path: Path,
    *,
    sitemap: str | None = None,
    outlinks: str | None = None,
) -> Path:
    """Build a synthetic evidence directory with all five required files."""
    directory = tmp_path / "evidence"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "sitemap.xml").write_text(
        sitemap if sitemap is not None else SIMPLEST_SITEMAP, encoding="utf-8"
    )
    (directory / "list_mode_export.csv").write_text("Source\n", encoding="utf-8")
    (directory / "internal_all.csv").write_text("Source\n", encoding="utf-8")
    (directory / "external_all.csv").write_text("Source\n", encoding="utf-8")
    (directory / "all_outlinks.csv").write_text(
        outlinks if outlinks is not None else SIMPLEST_OUTLINKS, encoding="utf-8"
    )
    return directory


def discovery_rows(connection: sqlite3.Connection) -> list[DiscoveryRecord]:
    rows = connection.execute(
        "SELECT id, url_id, crawl_run_id, source_type, source_ref, "
        "parent_url_id, discovered_raw_url, discovered_at "
        "FROM discoveries ORDER BY id ASC"
    ).fetchall()
    return [
        DiscoveryRecord(
            id=row[0],
            url_id=row[1],
            crawl_run_id=row[2],
            source_type=DiscoverySourceType(row[3]),
            source_ref=row[4],
            parent_url_id=row[5],
            discovered_raw_url=row[6],
            discovered_at=row[7],
        )
        for row in rows
    ]


def url_rows(connection: sqlite3.Connection) -> list[tuple[str, str]]:
    return [
        (row[0], row[1])
        for row in connection.execute(
            "SELECT raw_url, normalized_url FROM urls ORDER BY id ASC"
        ).fetchall()
    ]


# ----------------------------------------------------------------------
# Evidence validation
# ----------------------------------------------------------------------


def test_evidence_directory_missing(tmp_path: Path, repository: object) -> None:
    repo_instance, _ = repository
    with pytest.raises(ReconEvidenceMissingError):
        import_recon_seeds(
            tmp_path / "does-not-exist",
            repo_instance,
            observed_at=OBSERVED_AT,
        )


def test_evidence_directory_is_a_file(tmp_path: Path, repository: object) -> None:
    repo_instance, _ = repository
    regular_file = tmp_path / "not-a-directory"
    regular_file.write_text("x", encoding="utf-8")
    with pytest.raises(ReconEvidenceMissingError):
        import_recon_seeds(regular_file, repo_instance, observed_at=OBSERVED_AT)


def test_required_file_missing(tmp_path: Path, repository: object) -> None:
    repo_instance, _ = repository
    for missing in REQUIRED_FILES:
        directory = build_evidence(tmp_path / missing.replace("/", "_"))
        (directory / missing).unlink()
        with pytest.raises(ReconEvidenceMissingError):
            import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)


def test_sitemap_unreadable_raises_evidence_error(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, _ = repository
    directory = build_evidence(tmp_path / "unreadable")
    (directory / "sitemap.xml").chmod(0o000)
    with pytest.raises(ReconEvidenceMissingError):
        import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    (directory / "sitemap.xml").chmod(0o644)


def test_unsupported_sitemap_document_raises_evidence_format_error(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, _ = repository
    directory = build_evidence(
        tmp_path / "unsupported",
        sitemap='<?xml version="1.0"?><notasitemap/>',
    )
    with pytest.raises(ReconEvidenceFormatError):
        import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)


# ----------------------------------------------------------------------
# CSV header validation (BOM-safe)
# ----------------------------------------------------------------------


def test_missing_source_column_rejected(tmp_path: Path, repository: object) -> None:
    repo_instance, _ = repository
    directory = build_evidence(
        tmp_path / "no-source", outlinks="Destination\nhttps://x.example/\n"
    )
    with pytest.raises(ReconEvidenceFormatError):
        import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)


def test_missing_destination_column_rejected(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, _ = repository
    directory = build_evidence(
        tmp_path / "no-destination", outlinks="Source\nhttps://x.example/\n"
    )
    with pytest.raises(ReconEvidenceFormatError):
        import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)


def test_bom_prefixed_csv_header_parsed(tmp_path: Path, repository: object) -> None:
    repo_instance, _ = repository
    outlinks = (
        "\ufeffSource,Destination,Size (Bytes)\n"
        "https://bitmesra.ac.in/,https://bitmesra.ac.in/a,123\n"
    )
    directory = build_evidence(tmp_path / "bom", outlinks=outlinks)
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.outlink_rows_seen == 1
    assert result.outlink_observations_imported == 1


def test_unrelated_columns_do_not_affect_import(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, _ = repository
    outlinks = (
        "Type,Source,Destination,Size (Bytes),Alt Text,Anchor,Status Code\n"
        "text,https://bitmesra.ac.in/,https://bitmesra.ac.in/a,42,img,a,200\n"
    )
    directory = build_evidence(tmp_path / "extra-columns", outlinks=outlinks)
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.outlink_rows_seen == 1
    assert result.outlink_unique_raw_destinations == 1


# ----------------------------------------------------------------------
# Sitemap import
# ----------------------------------------------------------------------


def test_sitemap_url_imported_as_seed(tmp_path: Path, repository: object) -> None:
    repo_instance, connection = repository
    directory = build_evidence(
        tmp_path / "sitemap-seed",
        sitemap=(
            f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<urlset xmlns="{URLSET_NS}">'
            "<url><loc>https://bitmesra.ac.in/</loc></url>"
            "</urlset>"
        ),
        outlinks=HEADER_ONLY_OUTLINKS,
    )
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.sitemap_records_seen == 1
    assert result.sitemap_observations_imported == 1
    assert url_rows(connection) == [
        ("https://bitmesra.ac.in/", "https://bitmesra.ac.in/")
    ]


def test_sitemap_official_sitemap_provenance(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, connection = repository
    directory = build_evidence(tmp_path / "provenance", outlinks=HEADER_ONLY_OUTLINKS)
    import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    discoveries = discovery_rows(connection)
    assert all(
        d.source_type is DiscoverySourceType.OFFICIAL_SITEMAP for d in discoveries
    )
    assert discoveries[0].source_ref == "sitemap.xml:record:0"


def test_sitemap_duplicate_records_remain_distinct_observations(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, connection = repository
    directory = build_evidence(
        tmp_path / "dup-sitemap",
        sitemap=(
            f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<urlset xmlns="{URLSET_NS}">'
            "<url><loc>https://bitmesra.ac.in/</loc></url>"
            "<url><loc>https://bitmesra.ac.in/</loc></url>"
            "</urlset>"
        ),
        outlinks=HEADER_ONLY_OUTLINKS,
    )
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.sitemap_records_seen == 2
    assert result.sitemap_observations_imported == 2
    assert len(url_rows(connection)) == 1
    source_refs = [d.source_ref for d in discovery_rows(connection)]
    assert source_refs == ["sitemap.xml:record:0", "sitemap.xml:record:1"]


def test_valid_loc_with_malformed_lastmod_still_seeds(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, connection = repository
    directory = build_evidence(
        tmp_path / "bad-lastmod",
        sitemap=(
            f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<urlset xmlns="{URLSET_NS}">'
            "<url><loc>https://bitmesra.ac.in/a</loc>"
            "<lastmod>not-a-date</lastmod></url>"
            "</urlset>"
        ),
    )
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.sitemap_observations_imported == 1
    assert url_rows(connection) == [
        ("https://bitmesra.ac.in/a", "https://bitmesra.ac.in/a")
    ]
    assert len(result.review_issues) == 1
    issue = result.review_issues[0]
    assert issue.source_file == "sitemap.xml"
    assert issue.raw_url == "https://bitmesra.ac.in/a"
    assert "invalid_lastmod" in issue.warnings


def test_malformed_sitemap_loc_not_silently_repaired(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, connection = repository
    bad_url = "https://bitmesra.ac.in/foohttps://bitmesra.ac.in/bar"
    directory = build_evidence(
        tmp_path / "bad-loc",
        sitemap=(
            f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<urlset xmlns="{URLSET_NS}">'
            f"<url><loc>{bad_url}</loc></url>"
            "</urlset>"
        ),
        outlinks=HEADER_ONLY_OUTLINKS,
    )
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.sitemap_observations_imported == 0
    assert url_rows(connection) == []
    assert len(result.review_issues) == 1
    issue = result.review_issues[0]
    assert issue.raw_url == bad_url
    assert "embedded_absolute_url" in issue.warnings
    assert issue.suggested_repair is None


def test_sitemapindex_children_registered_without_fetch(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, connection = repository
    directory = build_evidence(
        tmp_path / "sitemapindex",
        sitemap=(
            f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<sitemapindex xmlns="{URLSET_NS}">'
            "<sitemap><loc>https://bitmesra.ac.in/sitemap-2.xml</loc></sitemap>"
            "</sitemapindex>"
        ),
        outlinks=HEADER_ONLY_OUTLINKS,
    )
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.sitemap_records_seen == 1
    assert result.sitemap_observations_imported == 1
    assert url_rows(connection) == [
        ("https://bitmesra.ac.in/sitemap-2.xml", "https://bitmesra.ac.in/sitemap-2.xml")
    ]
    assert discovery_rows(connection)[0].source_ref == "sitemap.xml:record:0"


# ----------------------------------------------------------------------
# Outlink import
# ----------------------------------------------------------------------


def test_outlink_row_parsed_and_imported(tmp_path: Path, repository: object) -> None:
    repo_instance, connection = repository
    directory = build_evidence(
        tmp_path / "outlink-row",
        sitemap=EMPTY_URLSET,
        outlinks=(
            "Source,Destination\nhttps://bitmesra.ac.in/,https://bitmesra.ac.in/a\n"
        ),
    )
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.outlink_rows_seen == 1
    assert result.outlink_unique_raw_destinations == 1
    assert result.outlink_observations_imported == 1
    assert url_rows(connection) == [
        ("https://bitmesra.ac.in/a", "https://bitmesra.ac.in/a")
    ]
    assert (
        discovery_rows(connection)[0].source_type
        is DiscoverySourceType.RECON_OUTLINK_EXPORT
    )


def test_exact_duplicate_destinations_dedupe_to_one_seed(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, connection = repository
    directory = build_evidence(
        tmp_path / "dup-outlink",
        sitemap=EMPTY_URLSET,
        outlinks=(
            "Source,Destination\n"
            "https://bitmesra.ac.in/,https://bitmesra.ac.in/a\n"
            "https://bitmesra.ac.in/b,https://bitmesra.ac.in/a\n"
            "https://bitmesra.ac.in/,https://bitmesra.ac.in/a\n"
        ),
    )
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.outlink_rows_seen == 3
    assert result.outlink_unique_raw_destinations == 1
    assert result.outlink_observations_imported == 1
    assert len(discovery_rows(connection)) == 1
    assert discovery_rows(connection)[0].source_ref == "all_outlinks.csv:row:2"


def test_first_occurrence_line_determines_source_ref(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, connection = repository
    directory = build_evidence(
        tmp_path / "first-row",
        sitemap=EMPTY_URLSET,
        outlinks=(
            "Source,Destination\n"
            "https://bitmesra.ac.in/x,https://bitmesra.ac.in/a\n"
            "https://bitmesra.ac.in/y,https://bitmesra.ac.in/b\n"
            "https://bitmesra.ac.in/x,https://bitmesra.ac.in/a\n"
        ),
    )
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.outlink_unique_raw_destinations == 2
    source_refs = {d.source_ref for d in discovery_rows(connection)}
    assert source_refs == {"all_outlinks.csv:row:2", "all_outlinks.csv:row:3"}


def test_different_spellings_same_identity_not_duplicated(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, connection = repository
    directory = build_evidence(
        tmp_path / "alias-identity",
        sitemap=EMPTY_URLSET,
        outlinks=(
            "Source,Destination\n"
            "https://bitmesra.ac.in/,https://www.bitmesra.ac.in/a\n"
            "https://bitmesra.ac.in/,https://bitmesra.ac.in/a\n"
        ),
    )
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.outlink_observations_imported == 2
    assert len(url_rows(connection)) == 1
    assert result.unique_normalized_identities_touched == 1


def test_raw_destination_evidence_preserved(tmp_path: Path, repository: object) -> None:
    repo_instance, connection = repository
    raw_destination = "HTTPS://WWW.BITMESRA.AC.IN/A"
    directory = build_evidence(
        tmp_path / "raw-preserve",
        sitemap=EMPTY_URLSET,
        outlinks=(f"Source,Destination\nhttps://bitmesra.ac.in/,{raw_destination}\n"),
    )
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.outlink_observations_imported == 1
    raw_url, normalized = url_rows(connection)[0]
    assert raw_url == raw_destination
    assert normalized == "https://bitmesra.ac.in/A"
    assert discovery_rows(connection)[0].discovered_raw_url == raw_destination


def test_malformed_destination_becomes_review_issue(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, connection = repository
    directory = build_evidence(
        tmp_path / "bad-dest",
        sitemap=EMPTY_URLSET,
        outlinks=("Source,Destination\nhttps://bitmesra.ac.in/,not a url at all\n"),
    )
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.outlink_observations_imported == 0
    assert url_rows(connection) == []
    assert len(result.review_issues) == 1
    issue = result.review_issues[0]
    assert issue.raw_url == "not a url at all"
    assert issue.source_ref == "all_outlinks.csv:row:2"


def test_suggested_repair_never_applied(tmp_path: Path, repository: object) -> None:
    repo_instance, connection = repository
    raw = "  https://bitmesra.ac.in/a  "
    directory = build_evidence(
        tmp_path / "suggested-repair",
        sitemap=EMPTY_URLSET,
        outlinks=f"Source,Destination\nhttps://bitmesra.ac.in/,{raw}\n",
    )
    result = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert result.outlink_observations_imported == 0
    assert url_rows(connection) == []
    assert len(result.review_issues) == 1
    issue = result.review_issues[0]
    assert issue.warnings == ("outer_whitespace",)
    assert issue.suggested_repair == "https://bitmesra.ac.in/a"


# ----------------------------------------------------------------------
# Registry semantics
# ----------------------------------------------------------------------


def test_classification_stays_unknown(tmp_path: Path, repository: object) -> None:
    repo_instance, connection = repository
    directory = build_evidence(tmp_path / "unknown-class", sitemap=EMPTY_URLSET)
    import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    rows = connection.execute("SELECT classification, crawl_state FROM urls").fetchall()
    assert rows == [(UrlClassification.UNKNOWN.value, CrawlState.PENDING.value)]


def test_crawl_state_stays_pending(tmp_path: Path, repository: object) -> None:
    repo_instance, connection = repository
    directory = build_evidence(tmp_path / "pending-state")
    import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    rows = connection.execute("SELECT classification, crawl_state FROM urls").fetchall()
    assert all(row[1] == CrawlState.PENDING.value for row in rows)


# ----------------------------------------------------------------------
# Idempotency and determinism
# ----------------------------------------------------------------------


def test_identical_repeat_import_is_idempotent(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, connection = repository
    directory = build_evidence(tmp_path / "idempotent")
    first = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    discoveries_after_first = len(discovery_rows(connection))
    second = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    assert second == first
    assert len(discovery_rows(connection)) == discoveries_after_first


def test_crawl_run_id_flows_into_provenance(tmp_path: Path, repository: object) -> None:
    repo_instance, connection = repository
    crawl_run = repo_instance.create_crawl_run(
        {"host": "bitmesra.ac.in", "live": False}
    )
    directory = build_evidence(tmp_path / "run-id")
    import_recon_seeds(
        directory,
        repo_instance,
        observed_at=OBSERVED_AT,
        crawl_run_id=crawl_run.id,
    )
    discoveries = discovery_rows(connection)
    assert len(discoveries) > 0
    assert all(d.crawl_run_id == crawl_run.id for d in discoveries)


def test_timezone_aware_observed_at_accepted(
    tmp_path: Path, repository: object
) -> None:
    repo_instance, _ = repository
    directory = build_evidence(tmp_path / "aware")
    result = import_recon_seeds(
        directory,
        repo_instance,
        observed_at=datetime(2026, 9, 22, 12, 0, 0, tzinfo=UTC),
    )
    assert result.sitemap_observations_imported >= 1


def test_naive_observed_at_rejected(tmp_path: Path, repository: object) -> None:
    repo_instance, _ = repository
    directory = build_evidence(tmp_path / "naive")
    with pytest.raises(ReconImportError):
        import_recon_seeds(
            directory,
            repo_instance,
            observed_at=datetime(2026, 9, 22, 10, 30, 0),
        )


def test_evidence_directory_untouched(tmp_path: Path, repository: object) -> None:
    repo_instance, _ = repository
    directory = build_evidence(tmp_path / "untouched")
    before = {
        path.name: path.read_bytes()
        for path in sorted(directory.iterdir())
        if path.is_file()
    }
    import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    after = {
        path.name: path.read_bytes()
        for path in sorted(directory.iterdir())
        if path.is_file()
    }
    assert after == before


def test_result_ordering_is_deterministic(tmp_path: Path, repository: object) -> None:
    repo_instance, _ = repository
    directory = build_evidence(
        tmp_path / "ordering",
        sitemap=(
            f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<urlset xmlns="{URLSET_NS}">'
            "<url><loc>https://bitmesra.ac.in/ahttps://bitmesra.ac.in/b</loc></url>"
            "<url><loc>not a url</loc></url>"
            "</urlset>"
        ),
        outlinks=(
            "Source,Destination\n"
            "https://bitmesra.ac.in/,not a url\n"
            "https://bitmesra.ac.in/,also bad\n"
        ),
    )
    first = import_recon_seeds(directory, repo_instance, observed_at=OBSERVED_AT)
    second_repo, _ = repository
    second = import_recon_seeds(directory, second_repo, observed_at=OBSERVED_AT)
    assert first == second
    assert [i.source_ref for i in first.review_issues] == [
        "sitemap.xml:record:0",
        "sitemap.xml:record:1",
        "all_outlinks.csv:row:2",
        "all_outlinks.csv:row:3",
    ]


# ----------------------------------------------------------------------
# Safety: no network
# ----------------------------------------------------------------------


def test_recon_module_has_no_network_imports(tmp_path: Path) -> None:
    import ast

    recon_root = Path(recon_package.__file__).parent
    forbidden = ("socket", "requests", "httpx")
    for source in recon_root.glob("*.py"):
        tree = ast.parse(source.read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.module is not None:
                    imported.add(node.module)
        for name in forbidden:
            assert not any(
                name == module or module.startswith(f"{name}.") for module in imported
            ), f"forbidden import in {source.name}: {name}"

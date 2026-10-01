"""Tests for the normalized snapshot exporter (CRAWL-025)."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bit_crawler.db import connect_database, migrate
from bit_crawler.http.models import CaseInsensitiveMapping, FetchResult
from bit_crawler.normalized_export import (
    COLLECTION_NAMES,
    COMPATIBILITY_CONTRACT_VERSION,
    COMPATIBILITY_MIN_READER_CONTRACT_VERSION,
    COMPATIBILITY_MIN_READER_SNAPSHOT_SCHEMA_VERSION,
    COMPATIBILITY_SNAPSHOT_SCHEMA_VERSION,
    GENERATOR_ID,
    GENERATOR_VERSION,
    SNAPSHOT_KIND,
    SNAPSHOT_SCHEMA_VERSION,
    SOURCE_INTEGRITY_POLICY_REVIEW,
    ConfigurationError,
    DuplicateEntityIdError,
    EvidenceInvariantError,
    NormalizedExportConfig,
    NormalizedExporter,
    parse_and_canonicalize_generated_at,
)
from bit_crawler.snapshots.store import SnapshotStore

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "extractors"
NEWS_HTML = (
    FIXTURES_DIR
    / "crawl024"
    / "7233a790d4b8fbc2401181b144f84e098a1d1269b31b9d9c0fccdd1a35dca369.html"
).read_bytes()
ACHIEVEMENT_HTML = (
    FIXTURES_DIR
    / "crawl024"
    / "fcec049d93dd9bcc3012f9de1f5349da925e3672ec5998d13e220f966874392f.html"
).read_bytes()
EVENT_HTML = (
    FIXTURES_DIR
    / "crawl024"
    / "a613af88368f5a58a06682b347f6b281c6da6c3d20fb1ce27b9500d282b3aaef.html"
).read_bytes()
PUB_HTML = (
    FIXTURES_DIR
    / "crawl024"
    / "07fdd598a8f0a619852382607e452b3a91fb9d28365b30be9d07e0df72b9db6b.html"
).read_bytes()
DEPT_HTML = (FIXTURES_DIR / "department" / "architecture-1-49.html").read_bytes()
PROFILE_HTML = (FIXTURES_DIR / "profile" / "abhijit-mustafi.html").read_bytes()
PROGRAM_HTML = (
    FIXTURES_DIR
    / "program"
    / "2ae3d7ac7333a6957b9b9ed2da53f9f5588e40857afa9b89f1c4da62a247db69.html"
).read_bytes()
DOC_WRAPPER_HTML = (
    FIXTURES_DIR
    / "document_wrapper"
    / "6968273496bd33b1a8b09ff311f420c431a29ec7fa3b823ecf3774277d4a9959.html"
).read_bytes()
NOTICE_HTML = (
    FIXTURES_DIR
    / "notices"
    / "8ffd32e9f4a094ba5d12b0412cb26c61696ed6d2caddfee349bb51df82453d12.html"
).read_bytes()
GENERIC_HTML = (FIXTURES_DIR / "generic_page" / "gate3-content-1-26.html").read_bytes()

SAMPLE_MANIFEST_SHA = "6d685a1595ab4492d9312cde52db3f838156458a98df4671aba24312d33c2edc"
SAMPLE_RUN_ID = "run-gate3-2026-09-28"
SAMPLE_GEN_AT = "2026-09-28T18:00:00Z"


def _populate_row_and_snapshot(
    conn: sqlite3.Connection,
    store: SnapshotStore,
    run_id: str,
    url: str,
    raw_html: bytes,
    content_type: str = "text/html; charset=utf-8",
    crawl_state: str = "fetched",
) -> str:
    sha = hashlib.sha256(raw_html).hexdigest()
    # Store snapshot body and metadata
    fetch_res = FetchResult(
        requested_url=url,
        normalized_url=url,
        method="GET",
        status_code=200,
        response_url=url,
        headers=CaseInsensitiveMapping({"content-type": content_type}),
        body=raw_html,
        attempt_count=1,
    )
    store.store(
        fetch_res,
        fetched_at=datetime(2026, 9, 28, 12, 0, 0, tzinfo=UTC),
        run_id=run_id,
    )

    path = url.split("bitmesra.ac.in", 1)[-1]
    if "?" in path:
        p, q = path.split("?", 1)
    else:
        p, q = path, ""

    conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, content_type, content_hash, "
        "first_seen_at, last_seen_at, fetched_at, fetch_count"
        ") VALUES (?, ?, 'https', 'bitmesra.ac.in', ?, ?, 'page', ?, 200, ?, ?, "
        "'2026-09-28T00:00:00Z', '2026-09-28T00:00:00Z', '2026-09-28T12:00:00Z', 1)",
        (url, url, p, q, crawl_state, content_type, sha),
    )
    return sha


# 1. Contract drift check: reads repository schema files
def test_schema_drift_and_contract_v2_alignment() -> None:
    schema_path = (
        Path(__file__).resolve().parent.parent.parent.parent
        / "packages"
        / "contracts"
        / "schemas"
        / "v2"
        / "normalized-snapshot.schema.json"
    )
    manifest_path = (
        Path(__file__).resolve().parent.parent.parent.parent
        / "packages"
        / "contracts"
        / "manifest.json"
    )

    assert schema_path.is_file(), f"v2 schema not found at {schema_path}"
    assert manifest_path.is_file(), f"manifest.json not found at {manifest_path}"

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    # Assert top-level constants and required keys
    assert schema["properties"]["snapshotKind"]["const"] == SNAPSHOT_KIND
    assert schema["properties"]["schemaVersion"]["const"] == SNAPSHOT_SCHEMA_VERSION
    assert schema["properties"]["generator"]["required"] == ["id", "version"]
    compat_props = schema["properties"]["compatibility"]["properties"]
    assert compat_props["contractVersion"]["const"] == (COMPATIBILITY_CONTRACT_VERSION)
    assert compat_props["minimumReaderContractVersion"]["const"] == (
        COMPATIBILITY_MIN_READER_CONTRACT_VERSION
    )
    assert compat_props["snapshotSchemaVersion"]["const"] == (
        COMPATIBILITY_SNAPSHOT_SCHEMA_VERSION
    )
    assert compat_props["minimumReaderSnapshotSchemaVersion"]["const"] == (
        COMPATIBILITY_MIN_READER_SNAPSHOT_SCHEMA_VERSION
    )

    # Assert all 11 collections are required
    schema_collections = schema["properties"]["entities"]["required"]
    assert set(schema_collections) == set(COLLECTION_NAMES)
    assert len(COLLECTION_NAMES) == 11

    # Assert manifest expectations
    assert manifest["contractVersion"] == 1
    assert "schemas/v2/normalized-snapshot.schema.json" in manifest["schemas"]


# 2. Envelope & Collection shape test
def test_envelope_shape_and_empty_collections(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)

    storage_root = tmp_path / "storage"
    run_dir = storage_root / SAMPLE_RUN_ID
    run_dir.mkdir(parents=True)

    output_dir = tmp_path / "out"

    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
        snapshot_version=1,
        evidence_label="Test Empty Run",
    )

    exporter = NormalizedExporter(config)
    paths = exporter.export()

    snapshot_file = paths["snapshot"]
    review_file = paths["review"]
    summary_file = paths["summary"]

    assert snapshot_file.is_file()
    assert review_file.is_file()
    assert summary_file.is_file()

    snap = json.loads(snapshot_file.read_text(encoding="utf-8"))
    assert snap["snapshotKind"] == SNAPSHOT_KIND
    assert snap["snapshotVersion"] == 1
    assert snap["schemaVersion"] == 2
    assert snap["generatedAt"] == SAMPLE_GEN_AT
    assert snap["generator"] == {"id": GENERATOR_ID, "version": GENERATOR_VERSION}
    assert snap["sourceEvidence"]["runId"] == SAMPLE_RUN_ID
    assert snap["sourceEvidence"]["evidenceManifestSha256"] == SAMPLE_MANIFEST_SHA
    assert snap["sourceEvidence"]["evidenceLabel"] == "Test Empty Run"

    assert snap["compatibility"]["contractVersion"] == 1
    assert snap["compatibility"]["snapshotSchemaVersion"] == 2

    # All 11 collections present and empty
    entities = snap["entities"]
    for col in COLLECTION_NAMES:
        assert col in entities
        assert entities[col] == []

    # Review sidecar
    rev = json.loads(review_file.read_text(encoding="utf-8"))
    assert rev["reviewSchemaVersion"] == 1
    assert rev["runId"] == SAMPLE_RUN_ID
    assert rev["items"] == []

    # Summary sidecar
    summary = json.loads(summary_file.read_text(encoding="utf-8"))
    assert summary["summarySchemaVersion"] == 1
    assert summary["sourceCounts"]["eligibleFetchedHtml"] == 0
    assert summary["sourceCounts"]["successfulSources"] == 0
    assert summary["sourceCounts"]["failedSources"] == 0
    assert summary["emptyCollections"] == list(COLLECTION_NAMES)


# 3. Single route dispatch tests
def test_route_dispatch_single_extractors(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    # Department: /edudepartment/1/49
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/edudepartment/1/49",
        DEPT_HTML,
    )
    # Profile: /Show_profile/1234
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/Show_profile/1234",
        PROFILE_HTML,
    )
    # Program: /course/details/1/UG/17
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/course/details/1/UG/17",
        PROGRAM_HTML,
    )
    # Document wrapper: /view/files/abcdef
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/view/files/abcdef",
        DOC_WRAPPER_HTML,
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )

    exporter = NormalizedExporter(config)
    paths = exporter.export()

    snap = json.loads(paths["snapshot"].read_text(encoding="utf-8"))
    assert len(snap["entities"]["departments"]) == 1
    assert len(snap["entities"]["people"]) == 1
    assert len(snap["entities"]["programs"]) == 1
    assert len(snap["entities"]["documents"]) == 1


# 4. Batch route dispatch tests
def test_route_dispatch_batch_extractors(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    # Notice: /updates/current/1/
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/updates/current/1/",
        NOTICE_HTML,
    )
    # Event: /Show_Events/1/500
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/Show_Events/1/500",
        EVENT_HTML,
    )
    # Publication: /publication/Details/1/51
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/publication/Details/1/51",
        PUB_HTML,
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )

    exporter = NormalizedExporter(config)
    paths = exporter.export()

    snap = json.loads(paths["snapshot"].read_text(encoding="utf-8"))
    assert len(snap["entities"]["notices"]) > 0
    assert len(snap["entities"]["events"]) > 0
    assert len(snap["entities"]["publications"]) > 0


# 5. News and achievement route dispatch
def test_route_dispatch_news_and_achievement(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    # News: /Show_edu_news/1/335/169
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/Show_edu_news/1/335/169",
        NEWS_HTML,
    )
    # Achievement: /achievement/details/1/281
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/achievement/details/1/281",
        ACHIEVEMENT_HTML,
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )

    exporter = NormalizedExporter(config)
    paths = exporter.export()

    snap = json.loads(paths["snapshot"].read_text(encoding="utf-8"))
    assert len(snap["entities"]["news"]) == 1
    assert len(snap["entities"]["achievements"]) == 1


# 6. Generic fallback for unknown route
def test_generic_fallback_for_unmatched_route(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    # Generic page
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/content/about-us",
        GENERIC_HTML,
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )

    exporter = NormalizedExporter(config)
    paths = exporter.export()

    snap = json.loads(paths["snapshot"].read_text(encoding="utf-8"))
    assert len(snap["entities"]["genericPages"]) == 1
    assert snap["entities"]["genericPages"][0]["entityType"] == "generic-page"


# 7. Route-specific failure results in extraction_error sidecar
# and NO GenericPage fallback
def test_route_specific_failure_records_review_and_no_generic_fallback(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    # Route-specific URL with invalid HTML (broken profile)
    broken_html = (
        b"<html><head><title>Broken</title></head>"
        b"<body>No stylepanel here</body></html>"
    )
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/Show_profile/9999",
        broken_html,
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )

    exporter = NormalizedExporter(config)
    paths = exporter.export()

    snap = json.loads(paths["snapshot"].read_text(encoding="utf-8"))
    rev = json.loads(paths["review"].read_text(encoding="utf-8"))
    summary = json.loads(paths["summary"].read_text(encoding="utf-8"))

    # Assert NOT added to people and NOT fallen back to genericPages
    assert snap["entities"]["people"] == []
    assert snap["entities"]["genericPages"] == []

    # Review sidecar has extraction_error
    assert len(rev["items"]) == 1
    item = rev["items"][0]
    assert item["status"] == "extraction_error"
    assert item["extractorId"] == "profile"
    assert item["errorType"] == "ProfileExtractionError"

    # Summary sidecar reflects 1 failed source
    assert summary["sourceCounts"]["eligibleFetchedHtml"] == 1
    assert summary["sourceCounts"]["successfulSources"] == 0
    assert summary["sourceCounts"]["failedSources"] == 1
    assert summary["reviewStatusCounts"]["extraction_error"] == 1


# 8. Review-required result: entity remains in snapshot AND gets review_required sidecar
def test_review_required_result_retained_and_recorded(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    # A generic page with boilerplate title triggers review_required
    placeholder_html = (
        b"<!DOCTYPE html><html><head><title>Under Construction</title></head>"
        b"<body><div class='content'><p>Coming soon</p></div></body></html>"
    )
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/placeholder-page",
        placeholder_html,
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )

    exporter = NormalizedExporter(config)
    paths = exporter.export()

    snap = json.loads(paths["snapshot"].read_text(encoding="utf-8"))
    rev = json.loads(paths["review"].read_text(encoding="utf-8"))

    # Entity is retained in snapshot
    assert len(snap["entities"]["genericPages"]) == 1
    # Review sidecar contains item
    assert len(rev["items"]) == 1
    assert rev["items"][0]["status"] == "review_required"
    assert rev["items"][0]["entityType"] == "generic-page"


def test_zero_batch_result_recorded_in_sidecar(tmp_path: Path, monkeypatch) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/updates/current/1/",
        NOTICE_HTML,
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )

    exporter = NormalizedExporter(config)
    # Simulate a batch extractor producing zero entities
    monkeypatch.setattr(
        exporter.dispatcher.batch_registry.get("notice"),
        "extract_many",
        lambda source, *, extracted_at: (),
    )
    paths = exporter.export()

    snap = json.loads(paths["snapshot"].read_text(encoding="utf-8"))
    rev = json.loads(paths["review"].read_text(encoding="utf-8"))
    summary = json.loads(paths["summary"].read_text(encoding="utf-8"))

    assert snap["entities"]["notices"] == []
    assert len(rev["items"]) == 1
    assert rev["items"][0]["status"] == "no_entities_extracted"
    assert rev["items"][0]["extractorId"] == "notice"
    assert summary["reviewStatusCounts"]["no_entities_extracted"] == 1


# 10. Duplicate entity ID: fatal invariant error
def test_duplicate_entity_id_fails_closed(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    # Ingest same notice listing HTML under two distinct listing URLs
    # Since Notice IDs derive from canonical key (title + date + target),
    # duplicate entity IDs are emitted across distinct sources.
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/updates/current/1/",
        NOTICE_HTML,
    )
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/updates/current/2/",
        NOTICE_HTML,
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )

    exporter = NormalizedExporter(config)
    with pytest.raises(DuplicateEntityIdError, match="Duplicate entity ID detected"):
        exporter.export()

    # Output directory must not contain final files
    assert not (output_dir / "normalized-snapshot-v2.json").exists()


# 11. Corrupt or missing snapshot body: fatal
def test_missing_or_corrupt_snapshot_body_fatal(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    run_dir = storage_root / SAMPLE_RUN_ID
    run_dir.mkdir(parents=True)

    # Insert row pointing to non-existent snapshot body
    conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, content_type, content_hash, "
        "first_seen_at, last_seen_at, fetched_at, fetch_count"
        ") VALUES ('https://bitmesra.ac.in/page', 'https://bitmesra.ac.in/page', "
        "'https', 'bitmesra.ac.in', '/page', '', 'page', 'fetched', 200, "
        "'text/html; charset=utf-8', "
        "'0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef', "
        "'2026-09-28T00:00:00Z', '2026-09-28T00:00:00Z', '2026-09-28T12:00:00Z', 1)"
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )

    exporter = NormalizedExporter(config)
    with pytest.raises(
        EvidenceInvariantError,
        match="Failed to retrieve or verify snapshot body",
    ):
        exporter.export()

    assert not (output_dir / "normalized-snapshot-v2.json").exists()


# 12. Missing content_hash on fetched HTML row: fatal
def test_missing_content_hash_on_fetched_html_fatal(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    (storage_root / SAMPLE_RUN_ID).mkdir(parents=True)

    conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, content_type, content_hash, "
        "first_seen_at, last_seen_at, fetched_at, fetch_count"
        ") VALUES ('https://bitmesra.ac.in/page', 'https://bitmesra.ac.in/page', "
        "'https', 'bitmesra.ac.in', '/page', '', 'page', 'fetched', 200, "
        "'text/html; charset=utf-8', NULL, "
        "'2026-09-28T00:00:00Z', '2026-09-28T00:00:00Z', '2026-09-28T12:00:00Z', 1)"
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )

    exporter = NormalizedExporter(config)
    with pytest.raises(
        EvidenceInvariantError,
        match="has missing or invalid content_hash",
    ):
        exporter.export()


# 13. Export determinism: byte-identical outputs across two dirs
def test_export_determinism_byte_identical(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/Show_edu_news/1/335/169",
        NEWS_HTML,
    )
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/achievement/details/1/281",
        ACHIEVEMENT_HTML,
    )
    conn.close()

    out1 = tmp_path / "out1"
    out2 = tmp_path / "out2"

    config1 = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(out1),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )
    config2 = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(out2),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )

    paths1 = NormalizedExporter(config1).export()
    paths2 = NormalizedExporter(config2).export()

    for k in ["snapshot", "review", "summary"]:
        b1 = paths1[k].read_bytes()
        b2 = paths2[k].read_bytes()
        assert b1 == b2, f"Output file {k} differed between deterministic runs"


# 14. Sorting: DB insertion order scrambled produces identical sorted result
def test_sorting_deterministic_regardless_of_insertion_order(tmp_path: Path) -> None:
    db1 = tmp_path / "db1.db"
    db2 = tmp_path / "db2.db"
    migrate(db1)
    migrate(db2)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    items = [
        ("https://bitmesra.ac.in/content/page-z", GENERIC_HTML),
        ("https://bitmesra.ac.in/content/page-a", GENERIC_HTML),
        ("https://bitmesra.ac.in/Show_edu_news/1/335/169", NEWS_HTML),
    ]

    # Insert in order
    conn1 = connect_database(db1)
    for url, h in items:
        _populate_row_and_snapshot(conn1, store, SAMPLE_RUN_ID, url, h)
    conn1.close()

    # Insert in reverse order
    conn2 = connect_database(db2)
    for url, h in reversed(items):
        _populate_row_and_snapshot(conn2, store, SAMPLE_RUN_ID, url, h)
    conn2.close()

    out1 = tmp_path / "out1"
    out2 = tmp_path / "out2"

    p1 = NormalizedExporter(
        NormalizedExportConfig(
            db_path=str(db1),
            storage_root=str(storage_root),
            run_id=SAMPLE_RUN_ID,
            output_dir=str(out1),
            generated_at=SAMPLE_GEN_AT,
            evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
        )
    ).export()

    p2 = NormalizedExporter(
        NormalizedExportConfig(
            db_path=str(db2),
            storage_root=str(storage_root),
            run_id=SAMPLE_RUN_ID,
            output_dir=str(out2),
            generated_at=SAMPLE_GEN_AT,
            evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
        )
    ).export()

    for k in ["snapshot", "review", "summary"]:
        assert p1[k].read_bytes() == p2[k].read_bytes()


# 15. DB read-only safety: export does not mutate DB
def test_db_read_only_safety(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/Show_edu_news/1/335/169",
        NEWS_HTML,
    )
    conn.close()

    db_bytes_before = db_file.read_bytes()

    out = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(out),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )
    NormalizedExporter(config).export()

    db_bytes_after = db_file.read_bytes()
    assert db_bytes_before == db_bytes_after


# 16. Overwrite flag validation
def test_overwrite_flag_behavior(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)

    storage_root = tmp_path / "storage"
    (storage_root / SAMPLE_RUN_ID).mkdir(parents=True)

    out = tmp_path / "out"
    out.mkdir(parents=True)
    (out / "normalized-snapshot-v2.json").write_text("existing", encoding="utf-8")

    config_no_overwrite = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(out),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
        overwrite=False,
    )
    with pytest.raises(ConfigurationError, match="Target output file\\(s\\) exist"):
        NormalizedExporter(config_no_overwrite)

    # With overwrite=True, succeeds and replaces file
    config_overwrite = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(out),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
        overwrite=True,
    )
    exporter = NormalizedExporter(config_overwrite)
    paths = exporter.export()
    assert paths["snapshot"].read_text(encoding="utf-8") != "existing"


# 17. Generated-at validation
def test_generated_at_validation() -> None:
    # Naive timestamp without timezone
    with pytest.raises(ConfigurationError, match="timezone-aware"):
        parse_and_canonicalize_generated_at("2026-09-28T18:00:00")

    # Invalid timestamp
    with pytest.raises(ConfigurationError, match="Invalid generated_at"):
        parse_and_canonicalize_generated_at("not-a-timestamp")

    # Timezone conversion canonicalized to UTC Z
    canonical, dt = parse_and_canonicalize_generated_at("2026-09-28T23:30:00+05:30")
    assert canonical == "2026-09-28T18:00:00Z"
    assert dt.tzinfo == UTC


# 18. Evidence manifest SHA256 and run_id validation
def test_evidence_manifest_sha_and_run_id_validation(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    storage_root = tmp_path / "storage"
    (storage_root / SAMPLE_RUN_ID).mkdir(parents=True)
    out = tmp_path / "out"

    # Bad SHA
    with pytest.raises(ConfigurationError, match="must be exactly 64 hex"):
        NormalizedExporter(
            NormalizedExportConfig(
                db_path=str(db_file),
                storage_root=str(storage_root),
                run_id=SAMPLE_RUN_ID,
                output_dir=str(out),
                generated_at=SAMPLE_GEN_AT,
                evidence_manifest_sha256="bad-sha",
            )
        )

    # Bad run-id
    with pytest.raises(ConfigurationError, match="Invalid run_id"):
        NormalizedExporter(
            NormalizedExportConfig(
                db_path=str(db_file),
                storage_root=str(storage_root),
                run_id="invalid/run/id",
                output_dir=str(out),
                generated_at=SAMPLE_GEN_AT,
                evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
            )
        )


# 19. No network imports in exporter package
def test_no_network_imports_in_exporter() -> None:

    # Confirm socket, requests, urllib.request are not imported in normalized_export
    import bit_crawler.normalized_export.dispatcher as disp_mod
    import bit_crawler.normalized_export.exporter as exp_mod

    for mod in [exp_mod, disp_mod]:
        src = Path(mod.__file__).read_text(encoding="utf-8")
        assert "requests" not in src
        assert "httpx" not in src
        assert "socket" not in src
        assert "urllib.request" not in src


# 20. MappingProxy cannot reach dump_canonical_json and causes TypeError if passed
def test_mappingproxy_cannot_reach_dump_canonical_json() -> None:
    from types import MappingProxyType

    from bit_crawler.normalized_export.exporter import dump_canonical_json

    proxy = MappingProxyType({"key": "val"})
    with pytest.raises(TypeError, match="mappingproxy"):
        dump_canonical_json({"entity": proxy})


# 21. Transactional publication rollback: fault injection on 2nd file
def test_transactional_rollback_on_publication_failure(
    tmp_path: Path, monkeypatch
) -> None:
    import os

    from bit_crawler.normalized_export.errors import OutputPublicationError

    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)
    _populate_row_and_snapshot(
        conn,
        store,
        SAMPLE_RUN_ID,
        "https://bitmesra.ac.in/content/test",
        GENERIC_HTML,
    )
    conn.close()

    out = tmp_path / "out"

    # Part A: Without overwrite (initial publication).
    # If the 2nd replace fails, rollback must ensure ZERO new final files remain.
    real_replace = os.replace
    replace_count = 0

    def mock_replace_fail_second(src, dst):
        nonlocal replace_count
        replace_count += 1
        # Target files are replaced in order: snapshot, review, summary
        if "normalization-review.json" in str(dst):
            raise OSError("Injected disk failure during second replace")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", mock_replace_fail_second)

    config_no_overwrite = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(out),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
        overwrite=False,
    )

    with pytest.raises(OutputPublicationError, match="Injected disk failure"):
        NormalizedExporter(config_no_overwrite).export()

    # Zero final files must exist
    assert not (out / "normalized-snapshot-v2.json").exists()
    assert not (out / "normalization-review.json").exists()
    assert not (out / "normalization-summary.json").exists()

    # Part B: With overwrite=True.
    # If targets already exist and 2nd replace fails,
    # prior targets must be restored intact.
    monkeypatch.undo()

    # Successfully publish initial files
    NormalizedExporter(config_no_overwrite).export()
    assert (out / "normalized-snapshot-v2.json").is_file()
    assert (out / "normalization-review.json").is_file()
    assert (out / "normalization-summary.json").is_file()

    snap_bytes = (out / "normalized-snapshot-v2.json").read_bytes()
    rev_bytes = (out / "normalization-review.json").read_bytes()
    sum_bytes = (out / "normalization-summary.json").read_bytes()

    # Now inject fault on overwrite run
    def mock_replace_fail_review(src, dst):
        # Fail when replacing review file
        if "normalization-review.json" in str(dst) and not str(src).startswith(
            str(out / ".bak_")
        ):
            raise OSError("Injected failure during overwrite second replace")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", mock_replace_fail_review)

    config_overwrite = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(out),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
        overwrite=True,
    )

    with pytest.raises(OutputPublicationError, match="Injected failure"):
        NormalizedExporter(config_overwrite).export()

    # Prior files must be restored completely and match exact prior bytes
    assert (out / "normalized-snapshot-v2.json").read_bytes() == snap_bytes
    assert (out / "normalization-review.json").read_bytes() == rev_bytes
    assert (out / "normalization-summary.json").read_bytes() == sum_bytes


# 22. CRAWL-025A: Default strict fails fatal on corrupt snapshot body
def test_default_strict_corrupt_body_fatal(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    run_dir = storage_root / SAMPLE_RUN_ID
    run_dir.mkdir(parents=True)

    expected_sha = "20961a7e1b6bbfaededce9042e3b791005f00e7781fe10c56a17615bb681e113"
    shard = expected_sha[:2]
    html_dir = run_dir / "html" / shard
    html_dir.mkdir(parents=True)
    body_file = html_dir / f"{expected_sha}.html"
    # Corrupt body (0 bytes or mismatched content)
    body_file.write_bytes(b"")

    conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, content_type, content_hash, "
        "first_seen_at, last_seen_at, fetched_at, fetch_count"
        ") VALUES ('https://bitmesra.ac.in/corrupt', 'https://bitmesra.ac.in/corrupt', "
        "'https', 'bitmesra.ac.in', '/corrupt', '', 'page', 'fetched', 200, "
        "'text/html; charset=utf-8', ?, "
        "'2026-09-28T00:00:00Z', '2026-09-28T00:00:00Z', '2026-09-28T12:00:00Z', 1)",
        (expected_sha,),
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
    )
    assert config.source_integrity_policy == "strict"

    exporter = NormalizedExporter(config)
    with pytest.raises(
        EvidenceInvariantError,
        match="Failed to retrieve or verify snapshot body",
    ):
        exporter.export()

    assert not (output_dir / "normalized-snapshot-v2.json").exists()
    assert not (output_dir / "normalization-review.json").exists()
    assert not (output_dir / "normalization-summary.json").exists()


# 23. CRAWL-025A: Explicit review mode quarantines corrupt body into review sidecar
def test_explicit_review_mode_corrupt_body_quarantined(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    # 1. Valid source
    valid_url = "https://bitmesra.ac.in/valid-page"
    valid_body = (
        b"<!DOCTYPE html><html><head><title>Valid Page</title></head>"
        b"<body><main>Valid content for BIT Mesra</main></body></html>"
    )
    valid_sha = hashlib.sha256(valid_body).hexdigest()
    fetch_res = FetchResult(
        requested_url=valid_url,
        normalized_url=valid_url,
        method="GET",
        status_code=200,
        response_url=valid_url,
        headers=CaseInsensitiveMapping({"content-type": "text/html; charset=utf-8"}),
        body=valid_body,
        attempt_count=1,
    )
    store.store(
        fetch_res,
        fetched_at=datetime(2026, 9, 28, 12, 0, 0, tzinfo=UTC),
        run_id=SAMPLE_RUN_ID,
    )

    # 2. Corrupt source
    corrupt_url = "https://bitmesra.ac.in/corrupt-page"
    corrupt_sha = "1efa867ad7b352b731c6b8bfcf6234f0e529cb0ab8d6040c64282f9a18b656d1"
    shard = corrupt_sha[:2]
    corrupt_dir = storage_root / SAMPLE_RUN_ID / "html" / shard
    corrupt_dir.mkdir(parents=True, exist_ok=True)
    corrupt_file = corrupt_dir / f"{corrupt_sha}.html"
    corrupt_file.write_bytes(b"")  # 0 bytes, SHA does not match expected_sha

    conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, content_type, content_hash, "
        "first_seen_at, last_seen_at, fetched_at, fetch_count"
        ") VALUES (?, ?, 'https', 'bitmesra.ac.in', '/valid-page', '', 'page', "
        "'fetched', 200, 'text/html; charset=utf-8', ?, "
        "'2026-09-28T00:00:00Z', '2026-09-28T00:00:00Z', '2026-09-28T12:00:00Z', 1)",
        (valid_url, valid_url, valid_sha),
    )
    conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, content_type, content_hash, "
        "first_seen_at, last_seen_at, fetched_at, fetch_count"
        ") VALUES (?, ?, 'https', 'bitmesra.ac.in', '/corrupt-page', '', 'page', "
        "'fetched', 200, 'text/html; charset=utf-8', ?, "
        "'2026-09-28T00:00:00Z', '2026-09-28T00:00:00Z', '2026-09-28T12:00:00Z', 1)",
        (corrupt_url, corrupt_url, corrupt_sha),
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
        source_integrity_policy=SOURCE_INTEGRITY_POLICY_REVIEW,
    )

    exporter = NormalizedExporter(config)
    emitted = exporter.export()

    assert len(emitted) == 3
    assert (output_dir / "normalized-snapshot-v2.json").is_file()
    assert (output_dir / "normalization-review.json").is_file()
    assert (output_dir / "normalization-summary.json").is_file()

    snap = json.loads(
        (output_dir / "normalized-snapshot-v2.json").read_text(encoding="utf-8")
    )
    rev = json.loads(
        (output_dir / "normalization-review.json").read_text(encoding="utf-8")
    )
    summary = json.loads(
        (output_dir / "normalization-summary.json").read_text(encoding="utf-8")
    )

    # Valid entity appears in normalized snapshot
    assert len(snap["entities"]["genericPages"]) == 1
    valid_entity = snap["entities"]["genericPages"][0]
    assert any(
        item.get("sourceUrl") == valid_url
        for item in valid_entity.get("provenance", [])
    )

    # Corrupt source produces no entity in any collection
    for col_name in COLLECTION_NAMES:
        for ent in snap["entities"][col_name]:
            source_urls = {
                item.get("sourceUrl")
                for item in ent.get("provenance", [])
                if isinstance(item, dict)
            }
            assert corrupt_url not in source_urls

    # Review sidecar has exactly one source_integrity_error
    assert len(rev["items"]) == 1
    item = rev["items"][0]
    assert item["status"] == "source_integrity_error"
    assert item["sourceUrl"] == corrupt_url
    assert item["sourceSnapshotId"] == corrupt_sha
    assert item["sourceSha256"] == corrupt_sha
    assert item["extractorId"] == "snapshot-integrity"
    assert item["errorType"] == "SnapshotIntegrityError"
    # errorMessage must NOT contain tmp_path or local absolute paths
    assert str(tmp_path) not in item["errorMessage"]
    assert "home" not in item["errorMessage"].lower()
    assert "users" not in item["errorMessage"].lower()
    assert "<path>" in item["errorMessage"]

    # Summary counts
    assert summary["sourceCounts"]["eligibleFetchedHtml"] == 2
    assert summary["sourceCounts"]["successfulSources"] == 1
    assert summary["sourceCounts"]["failedSources"] == 1
    assert summary["sourceCounts"]["sourcesWithReviewItems"] == 1

    assert summary["reviewStatusCounts"] == {
        "review_required": 0,
        "extraction_error": 0,
        "no_entities_extracted": 0,
        "source_integrity_error": 1,
    }
    assert summary["reviewReasonCounts"] == {
        "source_integrity_error": 1,
    }
    # Corrupt source is not dispatched, so extractorCounts only counts the valid source.
    assert summary["extractorCounts"] == {"generic-page": 1}


# 24. CRAWL-025A: Explicit review mode catches FileNotFoundError similarly
def test_explicit_review_mode_missing_body_quarantined(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    valid_url = "https://bitmesra.ac.in/valid-page"
    valid_body = (
        b"<!DOCTYPE html><html><head><title>Valid Page</title></head>"
        b"<body><main>Valid content</main></body></html>"
    )
    valid_sha = hashlib.sha256(valid_body).hexdigest()
    fetch_res = FetchResult(
        requested_url=valid_url,
        normalized_url=valid_url,
        method="GET",
        status_code=200,
        response_url=valid_url,
        headers=CaseInsensitiveMapping({"content-type": "text/html"}),
        body=valid_body,
        attempt_count=1,
    )
    store.store(
        fetch_res,
        fetched_at=datetime(2026, 9, 28, 12, 0, 0, tzinfo=UTC),
        run_id=SAMPLE_RUN_ID,
    )

    missing_url = "https://bitmesra.ac.in/missing-page"
    missing_sha = "10b39f4e4f18ff335082571ba0add82f1b06bb7f6f8eee007387e9814a19fb91"
    # Deliberately do not create missing_sha body file

    conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, content_type, content_hash, "
        "first_seen_at, last_seen_at, fetched_at, fetch_count"
        ") VALUES (?, ?, 'https', 'bitmesra.ac.in', '/valid-page', '', 'page', "
        "'fetched', 200, 'text/html', ?, "
        "'2026-09-28T00:00:00Z', '2026-09-28T00:00:00Z', '2026-09-28T12:00:00Z', 1)",
        (valid_url, valid_url, valid_sha),
    )
    conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, content_type, content_hash, "
        "first_seen_at, last_seen_at, fetched_at, fetch_count"
        ") VALUES (?, ?, 'https', 'bitmesra.ac.in', '/missing-page', '', 'page', "
        "'fetched', 200, 'text/html', ?, "
        "'2026-09-28T00:00:00Z', '2026-09-28T00:00:00Z', '2026-09-28T12:00:00Z', 1)",
        (missing_url, missing_url, missing_sha),
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
        source_integrity_policy=SOURCE_INTEGRITY_POLICY_REVIEW,
    )

    exporter = NormalizedExporter(config)
    exporter.export()

    rev = json.loads(
        (output_dir / "normalization-review.json").read_text(encoding="utf-8")
    )
    summary = json.loads(
        (output_dir / "normalization-summary.json").read_text(encoding="utf-8")
    )

    assert len(rev["items"]) == 1
    assert rev["items"][0]["status"] == "source_integrity_error"
    assert rev["items"][0]["errorType"] == "FileNotFoundError"
    assert str(tmp_path) not in rev["items"][0]["errorMessage"]
    assert "<path>" in rev["items"][0]["errorMessage"]

    assert summary["sourceCounts"] == {
        "eligibleFetchedHtml": 2,
        "successfulSources": 1,
        "failedSources": 1,
        "sourcesWithReviewItems": 1,
    }
    assert summary["reviewStatusCounts"]["source_integrity_error"] == 1
    assert summary["reviewReasonCounts"]["source_integrity_error"] == 1


# 25. CRAWL-025A: Non-FileNotFound/SnapshotIntegrity errors remain fatal in review mode
def test_non_integrity_errors_remain_fatal_in_review_mode(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    (storage_root / SAMPLE_RUN_ID).mkdir(parents=True)

    # Insert row with invalid content_hash (non-canonical / invalid length)
    conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, content_type, content_hash, "
        "first_seen_at, last_seen_at, fetched_at, fetch_count"
        ") VALUES ('https://bitmesra.ac.in/invalid-hash', "
        "'https://bitmesra.ac.in/invalid-hash', "
        "'https', 'bitmesra.ac.in', '/invalid-hash', '', 'page', 'fetched', 200, "
        "'text/html; charset=utf-8', 'not-a-valid-hex-hash', "
        "'2026-09-28T00:00:00Z', '2026-09-28T00:00:00Z', '2026-09-28T12:00:00Z', 1)"
    )
    conn.close()

    output_dir = tmp_path / "out"
    config = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(output_dir),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
        source_integrity_policy=SOURCE_INTEGRITY_POLICY_REVIEW,
    )

    exporter = NormalizedExporter(config)
    with pytest.raises(EvidenceInvariantError, match="missing or invalid content_hash"):
        exporter.export()

    # Invalid policy value rejected by configuration validation
    with pytest.raises(ConfigurationError, match="Invalid source_integrity_policy"):
        NormalizedExportConfig(
            db_path=str(db_file),
            storage_root=str(storage_root),
            run_id=SAMPLE_RUN_ID,
            output_dir=str(output_dir),
            generated_at=SAMPLE_GEN_AT,
            evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
            source_integrity_policy="invalid-policy",
        )
        NormalizedExporter(
            NormalizedExportConfig(
                db_path=str(db_file),
                storage_root=str(storage_root),
                run_id=SAMPLE_RUN_ID,
                output_dir=str(output_dir),
                generated_at=SAMPLE_GEN_AT,
                evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
                source_integrity_policy="invalid-policy",
            )
        )


# 26. CRAWL-025A: Review mode determinism produces byte-identical files
def test_review_mode_export_determinism(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    migrate(db_file)
    conn = connect_database(db_file)

    storage_root = tmp_path / "storage"
    store = SnapshotStore(storage_root, run_id=SAMPLE_RUN_ID)

    valid_url = "https://bitmesra.ac.in/content/about"
    valid_body = b"<!DOCTYPE html><html><body>About BIT</body></html>"
    valid_sha = hashlib.sha256(valid_body).hexdigest()
    fetch_res = FetchResult(
        requested_url=valid_url,
        normalized_url=valid_url,
        method="GET",
        status_code=200,
        response_url=valid_url,
        headers=CaseInsensitiveMapping({"content-type": "text/html"}),
        body=valid_body,
        attempt_count=1,
    )
    store.store(
        fetch_res,
        fetched_at=datetime(2026, 9, 28, 12, 0, 0, tzinfo=UTC),
        run_id=SAMPLE_RUN_ID,
    )

    corrupt_url = "https://bitmesra.ac.in/admission/content/1/27"
    corrupt_sha = "20961a7e1b6bbfaededce9042e3b791005f00e7781fe10c56a17615bb681e113"
    shard = corrupt_sha[:2]
    corrupt_dir = storage_root / SAMPLE_RUN_ID / "html" / shard
    corrupt_dir.mkdir(parents=True, exist_ok=True)
    (corrupt_dir / f"{corrupt_sha}.html").write_bytes(b"")

    conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, content_type, content_hash, "
        "first_seen_at, last_seen_at, fetched_at, fetch_count"
        ") VALUES (?, ?, 'https', 'bitmesra.ac.in', '/content/about', '', 'page', "
        "'fetched', 200, 'text/html', ?, "
        "'2026-09-28T00:00:00Z', '2026-09-28T00:00:00Z', '2026-09-28T12:00:00Z', 1)",
        (valid_url, valid_url, valid_sha),
    )
    conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, content_type, content_hash, "
        "first_seen_at, last_seen_at, fetched_at, fetch_count"
        ") VALUES (?, ?, 'https', 'bitmesra.ac.in', "
        "'/admission/content/1/27', '', 'page', "
        "'fetched', 200, 'text/html', ?, "
        "'2026-09-28T00:00:00Z', '2026-09-28T00:00:00Z', '2026-09-28T12:00:00Z', 1)",
        (corrupt_url, corrupt_url, corrupt_sha),
    )
    conn.close()

    out1 = tmp_path / "out1"
    out2 = tmp_path / "out2"

    cfg1 = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(out1),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
        source_integrity_policy=SOURCE_INTEGRITY_POLICY_REVIEW,
    )
    cfg2 = NormalizedExportConfig(
        db_path=str(db_file),
        storage_root=str(storage_root),
        run_id=SAMPLE_RUN_ID,
        output_dir=str(out2),
        generated_at=SAMPLE_GEN_AT,
        evidence_manifest_sha256=SAMPLE_MANIFEST_SHA,
        source_integrity_policy=SOURCE_INTEGRITY_POLICY_REVIEW,
    )

    NormalizedExporter(cfg1).export()
    NormalizedExporter(cfg2).export()

    for name in [
        "normalized-snapshot-v2.json",
        "normalization-review.json",
        "normalization-summary.json",
    ]:
        bytes1 = (out1 / name).read_bytes()
        bytes2 = (out2 / name).read_bytes()
        assert bytes1 == bytes2, f"File {name} differs between review-mode runs"

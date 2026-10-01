"""Tests for deterministic Gate-5 migration ledger generation (CRAWL-025B)."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

from bit_crawler.db import connect_database, migrate
from bit_crawler.migration_ledger import (
    MigrationLedgerConfig,
    MigrationLedgerConfigurationError,
    MigrationLedgerGenerator,
)

GENERATED_AT = "2026-10-01T13:00:00Z"
MANIFEST_SHA = "a" * 64


def _snapshot(path: Path, entities: dict[str, list[dict]]) -> None:
    payload = {
        "snapshotKind": "bit-mesra-public-content-snapshot",
        "schemaVersion": 2,
        "snapshotVersion": 1,
        "generatedAt": "2026-10-01T12:45:00Z",
        "generator": {"id": "test", "version": "1"},
        "compatibility": {},
        "sourceEvidence": {
            "runId": "gate4-derived-test",
            "evidenceManifestSha256": MANIFEST_SHA,
            "evidenceLabel": "test evidence",
        },
        "entities": entities,
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def _entity(
    entity_type: str,
    slug: str,
    source_url: str,
    *,
    suffix: str = "1",
) -> dict:
    return {
        "id": f"{entity_type}-{suffix}",
        "slug": slug,
        "entityType": entity_type,
        "provenance": [{"sourceUrl": source_url}],
    }


def _insert_url(
    conn: sqlite3.Connection,
    *,
    raw_url: str,
    normalized_url: str | None = None,
    classification: str = "page",
    crawl_state: str = "fetched",
    http_status: int | None = 200,
    error_code: str | None = None,
) -> int:
    normalized = normalized_url or raw_url
    from urllib.parse import urlsplit

    parts = urlsplit(normalized)
    cursor = conn.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, first_seen_at, last_seen_at, fetch_count, "
        "error_code"
        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)",
        (
            raw_url,
            normalized,
            parts.scheme or "https",
            parts.hostname or "",
            parts.path or "/",
            parts.query,
            classification,
            crawl_state,
            http_status,
            "2026-09-26T00:00:00+00:00",
            "2026-09-26T00:00:00+00:00",
            error_code,
        ),
    )
    assert cursor.lastrowid is not None
    return int(cursor.lastrowid)


def _config(tmp_path: Path, db: Path, snapshot: Path) -> MigrationLedgerConfig:
    return MigrationLedgerConfig(
        db_path=db,
        normalized_snapshot_path=snapshot,
        output_path=tmp_path / "migration-ledger.json",
        generated_at=GENERATED_AT,
    )


def test_specialized_entity_maps_to_clean_route(tmp_path: Path) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    conn = connect_database(db)
    url = "https://bitmesra.ac.in/edudepartment/1/51"
    _insert_url(conn, raw_url=url)
    conn.close()

    snapshot = tmp_path / "snapshot.json"
    _snapshot(
        snapshot,
        {"departments": [_entity("department", "bioengineering", url)]},
    )

    payload = MigrationLedgerGenerator(_config(tmp_path, db, snapshot)).generate()
    record = payload["records"][0]
    assert record["action"] == "MIGRATE"
    assert record["entity_id"] == "department-1"
    assert record["target_route"] == "/academics/departments/bioengineering"
    assert record["review_status"] == "PENDING"


def test_notice_listing_maps_to_collection_without_fake_entity_id(
    tmp_path: Path,
) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    conn = connect_database(db)
    url = "https://bitmesra.ac.in/updates/current/1"
    _insert_url(conn, raw_url=url)
    conn.close()

    snapshot = tmp_path / "snapshot.json"
    _snapshot(
        snapshot,
        {
            "notices": [
                _entity("notice", "one", url, suffix="1"),
                _entity("notice", "two", url, suffix="2"),
            ]
        },
    )

    record = MigrationLedgerGenerator(_config(tmp_path, db, snapshot)).generate()[
        "records"
    ][0]
    assert record["action"] == "MIGRATE"
    assert record["entity_id"] is None
    assert record["target_route"] == "/notices"


def test_generic_page_with_entity_remains_review_until_ia_mapping(
    tmp_path: Path,
) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    conn = connect_database(db)
    url = "https://bitmesra.ac.in/content/1/99"
    _insert_url(conn, raw_url=url)
    conn.close()

    snapshot = tmp_path / "snapshot.json"
    _snapshot(snapshot, {"genericPages": [_entity("generic-page", "gp", url)]})

    record = MigrationLedgerGenerator(_config(tmp_path, db, snapshot)).generate()[
        "records"
    ][0]
    assert record["action"] == "REVIEW"
    assert record["target_route"] is None
    assert record["review_status"] == "PENDING"


def test_terminal_404_is_broken_legacy(tmp_path: Path) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    conn = connect_database(db)
    url = "https://bitmesra.ac.in/dead"
    _insert_url(
        conn,
        raw_url=url,
        crawl_state="failed_terminal",
        http_status=404,
        error_code="http_404",
    )
    conn.close()
    snapshot = tmp_path / "snapshot.json"
    _snapshot(snapshot, {})

    record = MigrationLedgerGenerator(_config(tmp_path, db, snapshot)).generate()[
        "records"
    ][0]
    assert record["action"] == "BROKEN_LEGACY"
    assert record["review_status"] == "NOT_REQUIRED"
    assert "http_status=404" in record["source_status"]


def test_server_error_remains_review(tmp_path: Path) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    conn = connect_database(db)
    url = "https://bitmesra.ac.in/flaky"
    _insert_url(
        conn,
        raw_url=url,
        crawl_state="review_required",
        http_status=500,
        error_code="retry_exhausted",
    )
    conn.close()
    snapshot = tmp_path / "snapshot.json"
    _snapshot(snapshot, {})

    record = MigrationLedgerGenerator(_config(tmp_path, db, snapshot)).generate()[
        "records"
    ][0]
    assert record["action"] == "REVIEW"
    assert record["review_status"] == "PENDING"
    assert "retry_exhausted" in record["reason"]


def test_observed_redirect_is_preserved_for_review(tmp_path: Path) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    conn = connect_database(db)
    source = "https://bitmesra.ac.in/old"
    target = "https://bitmesra.ac.in/new"
    source_id = _insert_url(
        conn,
        raw_url=source,
        crawl_state="review_required",
        http_status=301,
        error_code="http_redirect",
    )
    target_id = _insert_url(
        conn, raw_url=target, crawl_state="pending", http_status=None
    )
    conn.execute(
        "INSERT INTO discoveries ("
        "url_id, source_type, source_ref, parent_url_id, discovered_raw_url, "
        "discovered_at"
        ") VALUES (?, 'redirect_destination', '', ?, ?, ?)",
        (
            target_id,
            source_id,
            target,
            "2026-09-26T00:00:00+00:00",
        ),
    )
    conn.close()
    snapshot = tmp_path / "snapshot.json"
    _snapshot(snapshot, {})

    records = MigrationLedgerGenerator(_config(tmp_path, db, snapshot)).generate()[
        "records"
    ]
    source_record = next(
        record for record in records if record["normalized_legacy_url"] == source
    )
    assert source_record["action"] == "REDIRECT"
    assert source_record["target_route"] == target
    assert source_record["review_status"] == "PENDING"


@pytest.mark.parametrize(
    ("classification", "url"),
    [
        ("protected_service", "https://erpportal.bitmesra.ac.in/"),
        ("external_service", "https://www.youtube.com/watch?v=test"),
    ],
)
def test_services_become_external_handoffs(
    tmp_path: Path,
    classification: str,
    url: str,
) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    conn = connect_database(db)
    _insert_url(
        conn,
        raw_url=url,
        classification=classification,
        crawl_state="excluded",
        http_status=None,
    )
    conn.close()
    snapshot = tmp_path / "snapshot.json"
    _snapshot(snapshot, {})

    record = MigrationLedgerGenerator(_config(tmp_path, db, snapshot)).generate()[
        "records"
    ][0]
    assert record["action"] == "EXTERNAL_SERVICE"
    assert record["target_route"] == url


@pytest.mark.parametrize(
    ("classification", "expected_reason_fragment"),
    [
        ("document", "first-class evidence"),
        ("legacy_template_junk_candidate", "template-junk"),
    ],
)
def test_documents_and_template_junk_are_not_silently_dropped(
    tmp_path: Path,
    classification: str,
    expected_reason_fragment: str,
) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    conn = connect_database(db)
    url = (
        "https://bitmesra.ac.in/file.pdf"
        if classification == "document"
        else "https://bitmesra.ac.in/shop.html"
    )
    _insert_url(
        conn,
        raw_url=url,
        classification=classification,
        crawl_state="excluded",
        http_status=None,
    )
    conn.close()
    snapshot = tmp_path / "snapshot.json"
    _snapshot(snapshot, {})

    record = MigrationLedgerGenerator(_config(tmp_path, db, snapshot)).generate()[
        "records"
    ][0]
    assert record["action"] == "REVIEW"
    assert record["review_status"] == "PENDING"
    assert expected_reason_fragment in record["reason"]


def test_other_bit_subdomain_is_reviewed_but_ordinary_external_and_asset_excluded(
    tmp_path: Path,
) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    conn = connect_database(db)
    review_url = "https://new.bitmesra.ac.in/"
    _insert_url(
        conn,
        raw_url=review_url,
        classification="other",
        crawl_state="excluded",
        http_status=None,
    )
    _insert_url(
        conn,
        raw_url="https://example.com/reference",
        classification="external_reference",
        crawl_state="excluded",
        http_status=None,
    )
    _insert_url(
        conn,
        raw_url="https://bitmesra.ac.in/image.jpg",
        classification="asset",
        crawl_state="excluded",
        http_status=None,
    )
    conn.close()
    snapshot = tmp_path / "snapshot.json"
    _snapshot(snapshot, {})

    records = MigrationLedgerGenerator(_config(tmp_path, db, snapshot)).generate()[
        "records"
    ]
    assert [record["normalized_legacy_url"] for record in records] == [review_url]
    assert records[0]["action"] == "REVIEW"


def test_output_is_deterministic_sorted_and_source_linked(tmp_path: Path) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    conn = connect_database(db)
    _insert_url(conn, raw_url="https://bitmesra.ac.in/z")
    _insert_url(conn, raw_url="https://bitmesra.ac.in/a")
    conn.close()
    snapshot = tmp_path / "snapshot.json"
    _snapshot(snapshot, {})

    first_cfg = _config(tmp_path, db, snapshot)
    first = MigrationLedgerGenerator(first_cfg)
    first_path = first.write()
    first_bytes = first_path.read_bytes()

    second_path = tmp_path / "second.json"
    second_cfg = MigrationLedgerConfig(
        db_path=db,
        normalized_snapshot_path=snapshot,
        output_path=second_path,
        generated_at=GENERATED_AT,
    )
    MigrationLedgerGenerator(second_cfg).write()
    assert second_path.read_bytes() == first_bytes

    payload = json.loads(first_bytes)
    assert payload["ledgerSchemaVersion"] == 1
    assert payload["generatedAt"] == GENERATED_AT
    assert payload["sourceEvidence"]["runId"] == "gate4-derived-test"
    assert payload["sourceEvidence"]["evidenceManifestSha256"] == MANIFEST_SHA
    assert [record["normalized_legacy_url"] for record in payload["records"]] == [
        "https://bitmesra.ac.in/a",
        "https://bitmesra.ac.in/z",
    ]


def test_generation_is_strictly_read_only(tmp_path: Path) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    conn = connect_database(db)
    _insert_url(conn, raw_url="https://bitmesra.ac.in/page")
    conn.close()
    before = hashlib.sha256(db.read_bytes()).hexdigest()

    snapshot = tmp_path / "snapshot.json"
    _snapshot(snapshot, {})
    MigrationLedgerGenerator(_config(tmp_path, db, snapshot)).generate()

    after = hashlib.sha256(db.read_bytes()).hexdigest()
    assert after == before


def test_overwrite_requires_explicit_opt_in(tmp_path: Path) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    snapshot = tmp_path / "snapshot.json"
    _snapshot(snapshot, {})
    output = tmp_path / "migration-ledger.json"
    output.write_text("{}\n", encoding="utf-8")

    with pytest.raises(MigrationLedgerConfigurationError, match="overwrite"):
        MigrationLedgerGenerator(
            MigrationLedgerConfig(
                db_path=db,
                normalized_snapshot_path=snapshot,
                output_path=output,
                generated_at=GENERATED_AT,
            )
        ).write()


def test_records_match_contract004_required_shape(tmp_path: Path) -> None:
    db = tmp_path / "crawler.db"
    migrate(db)
    conn = connect_database(db)
    _insert_url(conn, raw_url="https://bitmesra.ac.in/page")
    conn.close()
    snapshot = tmp_path / "snapshot.json"
    _snapshot(snapshot, {})

    payload = MigrationLedgerGenerator(_config(tmp_path, db, snapshot)).generate()
    schema_path = (
        Path(__file__).resolve().parent.parent.parent.parent
        / "packages"
        / "contracts"
        / "schemas"
        / "v1"
        / "migration-ledger.schema.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    required = set(schema["$" + "defs"]["migrationRecord"]["required"])
    actions = set(schema["$" + "defs"]["migrationAction"]["enum"])
    review_states = set(schema["$" + "defs"]["reviewStatus"]["enum"])

    assert payload["records"]
    for record in payload["records"]:
        assert set(record) == required
        assert record["action"] in actions
        assert record["review_status"] in review_states
        assert record["duplicate_group_id"] is None

"""CRAWL-026 deterministic migration parity report tests."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from bit_crawler.cli import main
from bit_crawler.db import connect_database, migrate
from bit_crawler.migration_ledger import (
    MigrationLedgerConfig,
    MigrationLedgerGenerator,
)
from bit_crawler.parity import (
    MigrationParityReporter,
    ParityConfigurationError,
    ParityReportConfig,
)

GENERATED_AT = "2026-10-01T14:00:00Z"
MANIFEST_SHA = "b" * 64


def _insert_url(
    connection: sqlite3.Connection,
    url: str,
    *,
    classification: str = "page",
    crawl_state: str = "fetched",
    http_status: int | None = 200,
) -> None:
    parts = urlsplit(url)
    connection.execute(
        "INSERT INTO urls ("
        "raw_url, normalized_url, scheme, host, path, query, classification, "
        "crawl_state, http_status, first_seen_at, last_seen_at, fetch_count"
        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",
        (
            url,
            url,
            parts.scheme,
            parts.hostname or "",
            parts.path or "/",
            parts.query,
            classification,
            crawl_state,
            http_status,
            "2026-09-26T00:00:00+00:00",
            "2026-09-26T00:00:00+00:00",
        ),
    )


def _entity(entity_id: str, entity_type: str, slug: str, source_url: str) -> dict:
    return {
        "id": entity_id,
        "slug": slug,
        "entityType": entity_type,
        "provenance": [{"sourceUrl": source_url}],
    }


def _write_snapshot(path: Path, entities: dict[str, list[dict]]) -> None:
    payload = {
        "snapshotKind": "bit-mesra-public-content-snapshot",
        "schemaVersion": 2,
        "snapshotVersion": 1,
        "generatedAt": "2026-10-01T12:45:00Z",
        "generator": {"id": "test", "version": "1"},
        "compatibility": {},
        "sourceEvidence": {
            "runId": "gate4-test",
            "evidenceManifestSha256": MANIFEST_SHA,
            "evidenceLabel": "test evidence",
        },
        "entities": entities,
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def _setup(
    tmp_path: Path,
    *,
    include_review: bool = False,
) -> tuple[Path, Path, Path]:
    db = tmp_path / "crawler.db"
    migrate(db)
    connection = connect_database(db)
    department_url = "https://bitmesra.ac.in/edudepartment/1/51"
    generic_url = "https://bitmesra.ac.in/content/1/99"
    _insert_url(connection, department_url)
    if include_review:
        _insert_url(connection, generic_url)
    connection.commit()
    connection.close()

    snapshot = tmp_path / "snapshot.json"
    entities: dict[str, list[dict]] = {
        "departments": [
            _entity("department-1", "department", "bioengineering", department_url)
        ],
        "genericPages": [],
    }
    if include_review:
        entities["genericPages"].append(
            _entity("generic-1", "generic-page", "legacy-page", generic_url)
        )
    _write_snapshot(snapshot, entities)

    ledger = tmp_path / "ledger.json"
    MigrationLedgerGenerator(
        MigrationLedgerConfig(
            db_path=db,
            normalized_snapshot_path=snapshot,
            output_path=ledger,
            generated_at=GENERATED_AT,
        )
    ).write()
    return db, snapshot, ledger


def _config(
    tmp_path: Path,
    db: Path,
    snapshot: Path,
    ledger: Path,
) -> ParityReportConfig:
    return ParityReportConfig(
        db_path=db,
        normalized_snapshot_path=snapshot,
        migration_ledger_path=ledger,
        output_path=tmp_path / "parity.json",
        generated_at=GENERATED_AT,
    )


def test_complete_ledger_passes_with_entity_provenance(tmp_path: Path) -> None:
    db, snapshot, ledger = _setup(tmp_path)
    report = MigrationParityReporter(_config(tmp_path, db, snapshot, ledger)).generate()

    assert report["result"] == "PASS"
    assert report["coverageStatus"] == "COMPLETE"
    assert report["counts"]["expectedInScopeLegacyUrls"] == 1
    assert report["counts"]["missingFromLedger"] == 0
    assert report["counts"]["normalizedEntities"] == 1
    assert report["counts"]["normalizedEntitiesWithoutLedgerSource"] == 0
    assert report["actionCounts"]["MIGRATE"] == 1
    assert all(report["checks"].values())


def test_review_record_is_covered_but_remains_visible(tmp_path: Path) -> None:
    db, snapshot, ledger = _setup(tmp_path, include_review=True)
    report = MigrationParityReporter(_config(tmp_path, db, snapshot, ledger)).generate()

    assert report["result"] == "PASS"
    assert report["coverageStatus"] == "COMPLETE_WITH_REVIEW"
    assert report["counts"]["unresolvedReviewRecords"] == 1
    assert report["actionCounts"]["REVIEW"] == 1
    assert report["counts"]["missingFromLedger"] == 0


def test_missing_legacy_url_fails_coverage(tmp_path: Path) -> None:
    db, snapshot, ledger = _setup(tmp_path, include_review=True)
    payload = json.loads(ledger.read_text(encoding="utf-8"))
    payload["records"] = payload["records"][:1]
    ledger.write_text(json.dumps(payload), encoding="utf-8")

    report = MigrationParityReporter(_config(tmp_path, db, snapshot, ledger)).generate()

    assert report["result"] == "FAIL"
    assert report["coverageStatus"] == "INCOMPLETE"
    assert report["counts"]["missingFromLedger"] == 1
    assert report["checks"]["completeLegacyCoverage"] is False


def test_duplicate_and_unexpected_ledger_urls_are_reported(tmp_path: Path) -> None:
    db, snapshot, ledger = _setup(tmp_path)
    payload = json.loads(ledger.read_text(encoding="utf-8"))
    duplicate = dict(payload["records"][0])
    payload["records"].append(duplicate)
    unexpected = dict(payload["records"][0])
    unexpected["legacy_url"] = "https://bitmesra.ac.in/not-in-db"
    unexpected["normalized_legacy_url"] = "https://bitmesra.ac.in/not-in-db"
    payload["records"].append(unexpected)
    ledger.write_text(json.dumps(payload), encoding="utf-8")

    report = MigrationParityReporter(_config(tmp_path, db, snapshot, ledger)).generate()

    assert report["result"] == "FAIL"
    assert report["counts"]["duplicateLedgerUrls"] == 1
    assert report["counts"]["unexpectedLedgerUrls"] == 1


def test_source_evidence_mismatch_fails(tmp_path: Path) -> None:
    db, snapshot, ledger = _setup(tmp_path)
    payload = json.loads(ledger.read_text(encoding="utf-8"))
    payload["sourceEvidence"]["runId"] = "different-run"
    ledger.write_text(json.dumps(payload), encoding="utf-8")

    report = MigrationParityReporter(_config(tmp_path, db, snapshot, ledger)).generate()
    assert report["result"] == "FAIL"
    assert report["checks"]["sourceEvidenceMatches"] is False


def test_unknown_migrate_entity_reference_fails(tmp_path: Path) -> None:
    db, snapshot, ledger = _setup(tmp_path)
    payload = json.loads(ledger.read_text(encoding="utf-8"))
    payload["records"][0]["entity_id"] = "missing-entity"
    ledger.write_text(json.dumps(payload), encoding="utf-8")

    report = MigrationParityReporter(_config(tmp_path, db, snapshot, ledger)).generate()
    assert report["result"] == "FAIL"
    assert report["counts"]["missingFromLedger"] == 0
    assert len(report["discrepancies"]["unknownEntityReferences"]) == 1


def test_migrate_provenance_mismatch_fails(tmp_path: Path) -> None:
    db, snapshot, ledger = _setup(tmp_path)
    payload = json.loads(ledger.read_text(encoding="utf-8"))
    payload["records"][0]["normalized_legacy_url"] = (
        "https://bitmesra.ac.in/edudepartment/1/999"
    )
    payload["records"][0]["legacy_url"] = payload["records"][0]["normalized_legacy_url"]
    ledger.write_text(json.dumps(payload), encoding="utf-8")

    report = MigrationParityReporter(_config(tmp_path, db, snapshot, ledger)).generate()
    assert report["result"] == "FAIL"
    assert report["checks"]["migrateProvenanceMatches"] is False


def test_normalized_entity_without_any_ledger_source_fails(tmp_path: Path) -> None:
    db, snapshot, ledger = _setup(tmp_path)
    payload = json.loads(snapshot.read_text(encoding="utf-8"))
    payload["entities"]["genericPages"].append(
        _entity(
            "orphan-1",
            "generic-page",
            "orphan",
            "https://bitmesra.ac.in/orphan-source",
        )
    )
    snapshot.write_text(json.dumps(payload), encoding="utf-8")

    report = MigrationParityReporter(_config(tmp_path, db, snapshot, ledger)).generate()
    assert report["result"] == "FAIL"
    assert report["counts"]["normalizedEntitiesWithoutLedgerSource"] == 1


def test_report_write_is_deterministic_and_database_read_only(
    tmp_path: Path,
) -> None:
    db, snapshot, ledger = _setup(tmp_path)
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    config = _config(tmp_path, db, snapshot, ledger)
    reporter = MigrationParityReporter(config)
    first = reporter.generate()
    reporter.write(first)
    first_bytes = config.output_path.read_bytes()

    second_path = tmp_path / "parity-2.json"
    second_config = ParityReportConfig(
        db_path=db,
        normalized_snapshot_path=snapshot,
        migration_ledger_path=ledger,
        output_path=second_path,
        generated_at=GENERATED_AT,
    )
    MigrationParityReporter(second_config).write()
    assert second_path.read_bytes() == first_bytes
    assert hashlib.sha256(db.read_bytes()).hexdigest() == before


def test_overwrite_requires_explicit_opt_in(tmp_path: Path) -> None:
    db, snapshot, ledger = _setup(tmp_path)
    config = _config(tmp_path, db, snapshot, ledger)
    config.output_path.write_text("{}\n", encoding="utf-8")
    with pytest.raises(ParityConfigurationError, match="overwrite"):
        MigrationParityReporter(config).generate()


def test_cli_returns_zero_for_pass_and_three_for_parity_failure(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    db, snapshot, ledger = _setup(tmp_path)
    output = tmp_path / "cli-parity.json"
    argv = [
        "migration-parity",
        "--db",
        str(db),
        "--snapshot",
        str(snapshot),
        "--ledger",
        str(ledger),
        "--output",
        str(output),
        "--generated-at",
        GENERATED_AT,
    ]
    assert main(argv) == 0
    assert output.is_file()
    assert "Result: PASS" in capsys.readouterr().out

    payload = json.loads(ledger.read_text(encoding="utf-8"))
    payload["records"] = []
    ledger.write_text(json.dumps(payload), encoding="utf-8")
    failed_output = tmp_path / "cli-fail.json"
    failed_argv = [
        "migration-parity",
        "--db",
        str(db),
        "--snapshot",
        str(snapshot),
        "--ledger",
        str(ledger),
        "--output",
        str(failed_output),
        "--generated-at",
        GENERATED_AT,
    ]
    assert main(failed_argv) == 3
    assert "Result: FAIL" in capsys.readouterr().out

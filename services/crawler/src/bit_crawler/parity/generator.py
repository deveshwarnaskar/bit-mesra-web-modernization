"""Deterministic Gate-6 migration parity report.

CRAWL-026 compares the frozen crawler inventory, normalized snapshot, and
CONTRACT-004 migration ledger. The report is strictly read-only, offline, and
mechanical: REVIEW records count as covered but remain visibly unresolved.
"""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from bit_crawler.migration_ledger.generator import _in_scope
from bit_crawler.parity.errors import ParityConfigurationError, ParityDataError
from bit_crawler.parity.models import ParityReportConfig

RESULT_PASS = "PASS"
RESULT_FAIL = "FAIL"


def _canonical_generated_at(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ParityConfigurationError("generated_at must be valid ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ParityConfigurationError("generated_at must be timezone-aware")
    return parsed.isoformat().replace("+00:00", "Z")


def _load_json(path: Path, label: str) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ParityDataError(f"unable to read {label}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ParityDataError(f"{label} must be a JSON object")
    return payload


def _source_evidence(payload: dict[str, Any], label: str) -> dict[str, str]:
    source = payload.get("sourceEvidence")
    if not isinstance(source, dict):
        raise ParityDataError(f"{label} must contain sourceEvidence")
    run_id = source.get("runId")
    manifest = source.get("evidenceManifestSha256")
    if not isinstance(run_id, str) or not run_id:
        raise ParityDataError(f"{label} sourceEvidence.runId is required")
    if (
        not isinstance(manifest, str)
        or len(manifest) != 64
        or any(ch not in "0123456789abcdefABCDEF" for ch in manifest)
    ):
        raise ParityDataError(
            f"{label} sourceEvidence.evidenceManifestSha256 must be 64 hex"
        )
    result = {
        "runId": run_id,
        "evidenceManifestSha256": manifest.lower(),
    }
    evidence_label = source.get("evidenceLabel")
    if isinstance(evidence_label, str) and evidence_label:
        result["evidenceLabel"] = evidence_label
    return result


def _expected_legacy_urls(db_path: Path) -> tuple[str, ...]:
    uri = f"file:{db_path.resolve().as_posix()}?mode=ro"
    try:
        connection = sqlite3.connect(uri, uri=True)
    except sqlite3.Error as exc:
        raise ParityDataError(
            f"unable to open crawler database read-only: {exc}"
        ) from exc
    connection.row_factory = sqlite3.Row
    try:
        rows = connection.execute(
            "SELECT id, raw_url, normalized_url, host, classification, "
            "crawl_state, http_status, error_code FROM urls "
            "ORDER BY normalized_url, id"
        ).fetchall()
    except sqlite3.Error as exc:
        raise ParityDataError(f"unable to read crawler URL inventory: {exc}") from exc
    finally:
        connection.close()

    return tuple(sorted({row["normalized_url"] for row in rows if _in_scope(row)}))


def _ledger_records(
    ledger: dict[str, Any],
) -> tuple[list[dict[str, Any]], tuple[str, ...]]:
    records = ledger.get("records")
    if not isinstance(records, list):
        raise ParityDataError("migration ledger records must be an array")

    normalized_urls: list[str] = []
    validated: list[dict[str, Any]] = []
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ParityDataError(f"migration ledger record {index} is not an object")
        normalized = record.get("normalized_legacy_url")
        action = record.get("action")
        if not isinstance(normalized, str) or not normalized:
            raise ParityDataError(
                f"migration ledger record {index} lacks normalized_legacy_url"
            )
        if action not in {
            "MIGRATE",
            "REDIRECT",
            "ARCHIVE",
            "EXTERNAL_SERVICE",
            "BROKEN_LEGACY",
            "REVIEW",
        }:
            raise ParityDataError(
                f"migration ledger record {index} has invalid action {action!r}"
            )
        normalized_urls.append(normalized)
        validated.append(record)
    return validated, tuple(normalized_urls)


def _snapshot_entities(
    snapshot: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], dict[str, tuple[str, ...]]]:
    collections = snapshot.get("entities")
    if not isinstance(collections, dict):
        raise ParityDataError("normalized snapshot must contain entities object")

    entities: dict[str, dict[str, Any]] = {}
    provenance: dict[str, tuple[str, ...]] = {}
    for collection_name in sorted(collections):
        items = collections[collection_name]
        if not isinstance(items, list):
            raise ParityDataError(
                f"normalized collection {collection_name!r} must be an array"
            )
        for item in items:
            if not isinstance(item, dict):
                raise ParityDataError(
                    f"normalized collection {collection_name!r} has invalid item"
                )
            entity_id = item.get("id")
            entity_type = item.get("entityType")
            sources = item.get("provenance")
            if not isinstance(entity_id, str) or not entity_id:
                raise ParityDataError("normalized entity is missing id")
            if entity_id in entities:
                raise ParityDataError(f"duplicate normalized entity id: {entity_id}")
            if not isinstance(entity_type, str) or not entity_type:
                raise ParityDataError(f"entity {entity_id} is missing entityType")
            if not isinstance(sources, list) or not sources:
                raise ParityDataError(f"entity {entity_id} has no provenance")
            source_urls = sorted(
                {
                    entry.get("sourceUrl")
                    for entry in sources
                    if isinstance(entry, dict)
                    and isinstance(entry.get("sourceUrl"), str)
                    and entry.get("sourceUrl")
                }
            )
            if not source_urls:
                raise ParityDataError(
                    f"entity {entity_id} has no provenance source URL"
                )
            entities[entity_id] = item
            provenance[entity_id] = tuple(source_urls)
    return entities, provenance


def _duplicate_values(values: tuple[str, ...]) -> tuple[str, ...]:
    counts = Counter(values)
    return tuple(sorted(value for value, count in counts.items() if count > 1))


class MigrationParityReporter:
    """Compare crawler inventory, normalized entities, and migration ledger."""

    def __init__(self, config: ParityReportConfig) -> None:
        self.config = config

    def _validate(self) -> str:
        for path, label in (
            (self.config.db_path, "database"),
            (self.config.normalized_snapshot_path, "normalized snapshot"),
            (self.config.migration_ledger_path, "migration ledger"),
        ):
            if not path.is_file():
                raise ParityConfigurationError(f"{label} path is not a file: {path}")
        if self.config.output_path.exists() and not self.config.overwrite:
            raise ParityConfigurationError(
                "output path already exists; pass overwrite explicitly"
            )
        if self.config.output_path.exists() and self.config.output_path.is_dir():
            raise ParityConfigurationError("output path must be a JSON file")
        return _canonical_generated_at(self.config.generated_at)

    def generate(self) -> dict[str, Any]:
        generated_at = self._validate()
        snapshot = _load_json(self.config.normalized_snapshot_path, "snapshot")
        ledger = _load_json(self.config.migration_ledger_path, "migration ledger")

        snapshot_source = _source_evidence(snapshot, "snapshot")
        ledger_source = _source_evidence(ledger, "migration ledger")
        source_evidence_match = snapshot_source == ledger_source

        expected_urls = _expected_legacy_urls(self.config.db_path)
        records, ledger_urls = _ledger_records(ledger)
        duplicates = _duplicate_values(ledger_urls)
        unique_ledger_urls = set(ledger_urls)
        expected_set = set(expected_urls)
        missing_urls = tuple(sorted(expected_set - unique_ledger_urls))
        unexpected_urls = tuple(sorted(unique_ledger_urls - expected_set))

        entities, provenance_by_id = _snapshot_entities(snapshot)
        ledger_url_set = set(ledger_urls)
        action_counts = Counter(record["action"] for record in records)
        unresolved_records = tuple(
            sorted(
                record["normalized_legacy_url"]
                for record in records
                if record["action"] == "REVIEW"
            )
        )

        unknown_entity_references: list[dict[str, str]] = []
        migrate_provenance_mismatches: list[dict[str, str]] = []
        for record in records:
            if record["action"] != "MIGRATE":
                continue
            entity_id = record.get("entity_id")
            if entity_id is None:
                continue
            if not isinstance(entity_id, str) or entity_id not in entities:
                unknown_entity_references.append(
                    {
                        "normalizedLegacyUrl": record["normalized_legacy_url"],
                        "entityId": str(entity_id),
                    }
                )
                continue
            if record["normalized_legacy_url"] not in provenance_by_id[entity_id]:
                migrate_provenance_mismatches.append(
                    {
                        "normalizedLegacyUrl": record["normalized_legacy_url"],
                        "entityId": entity_id,
                    }
                )

        entities_without_ledger_source: list[dict[str, Any]] = []
        entities_with_ledger_source = 0
        for entity_id in sorted(entities):
            source_urls = provenance_by_id[entity_id]
            matched = tuple(url for url in source_urls if url in ledger_url_set)
            if matched:
                entities_with_ledger_source += 1
                continue
            entity = entities[entity_id]
            entities_without_ledger_source.append(
                {
                    "entityId": entity_id,
                    "entityType": entity["entityType"],
                    "sourceUrls": list(source_urls),
                }
            )

        checks = {
            "sourceEvidenceMatches": source_evidence_match,
            "completeLegacyCoverage": not missing_urls,
            "noUnexpectedLedgerUrls": not unexpected_urls,
            "noDuplicateLedgerUrls": not duplicates,
            "migrateEntityReferencesValid": not unknown_entity_references,
            "migrateProvenanceMatches": not migrate_provenance_mismatches,
            "normalizedEntitiesLinkedToLedger": not entities_without_ledger_source,
        }
        result = RESULT_PASS if all(checks.values()) else RESULT_FAIL
        coverage_status = (
            "COMPLETE_WITH_REVIEW"
            if result == RESULT_PASS and unresolved_records
            else "COMPLETE"
            if result == RESULT_PASS
            else "INCOMPLETE"
        )

        return {
            "reportSchemaVersion": 1,
            "generatedAt": generated_at,
            "result": result,
            "coverageStatus": coverage_status,
            "sourceEvidence": snapshot_source,
            "counts": {
                "expectedInScopeLegacyUrls": len(expected_urls),
                "ledgerRecords": len(records),
                "uniqueLedgerUrls": len(unique_ledger_urls),
                "missingFromLedger": len(missing_urls),
                "unexpectedLedgerUrls": len(unexpected_urls),
                "duplicateLedgerUrls": len(duplicates),
                "normalizedEntities": len(entities),
                "normalizedEntitiesWithLedgerSource": entities_with_ledger_source,
                "normalizedEntitiesWithoutLedgerSource": len(
                    entities_without_ledger_source
                ),
                "unresolvedReviewRecords": len(unresolved_records),
                "resolvedDispositionRecords": len(records) - len(unresolved_records),
            },
            "actionCounts": {
                action: action_counts.get(action, 0)
                for action in (
                    "MIGRATE",
                    "REDIRECT",
                    "ARCHIVE",
                    "EXTERNAL_SERVICE",
                    "BROKEN_LEGACY",
                    "REVIEW",
                )
            },
            "checks": checks,
            "discrepancies": {
                "missingLegacyUrls": list(missing_urls),
                "unexpectedLedgerUrls": list(unexpected_urls),
                "duplicateLedgerUrls": list(duplicates),
                "unknownEntityReferences": sorted(
                    unknown_entity_references,
                    key=lambda item: (
                        item["normalizedLegacyUrl"],
                        item["entityId"],
                    ),
                ),
                "migrateProvenanceMismatches": sorted(
                    migrate_provenance_mismatches,
                    key=lambda item: (
                        item["normalizedLegacyUrl"],
                        item["entityId"],
                    ),
                ),
                "normalizedEntitiesWithoutLedgerSource": entities_without_ledger_source,
            },
        }

    def write(self, payload: dict[str, Any] | None = None) -> Path:
        if payload is None:
            payload = self.generate()
        self.config.output_path.parent.mkdir(parents=True, exist_ok=True)
        rendered = (
            json.dumps(
                payload,
                indent=2,
                sort_keys=True,
                ensure_ascii=False,
            )
            + "\n"
        )
        fd, temporary = tempfile.mkstemp(
            prefix=f".{self.config.output_path.name}.",
            suffix=".tmp",
            dir=self.config.output_path.parent,
        )
        temp_path = Path(temporary)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(rendered)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_path, self.config.output_path)
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise
        return self.config.output_path


__all__ = [
    "MigrationParityReporter",
    "RESULT_FAIL",
    "RESULT_PASS",
]

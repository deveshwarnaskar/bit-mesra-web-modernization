"""Deterministic, read-only Gate-5 migration ledger generator.

The generator maps frozen crawler evidence plus a reviewed normalized snapshot
to the CONTRACT-004 migration-ledger shape.  It never deletes source evidence,
never performs network I/O, and deliberately leaves uncertain IA decisions in
REVIEW rather than fabricating routes.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from bit_crawler.migration_ledger.errors import (
    MigrationLedgerConfigurationError,
    MigrationLedgerDataError,
)
from bit_crawler.migration_ledger.models import (
    EntityRef,
    MigrationLedgerConfig,
    MigrationRecord,
)

_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")

# Gate-5 ledger scope: public BIT page/document/service identities.  Generic
# external references and static assets are first-class link evidence but are
# not legacy page routes and therefore do not receive page migration actions.
_INCLUDED_CLASSIFICATIONS = frozenset(
    {
        "page",
        "document",
        "protected_service",
        "external_service",
        "legacy_template_junk_candidate",
    }
)

_SINGLE_ENTITY_ROUTES: dict[str, str] = {
    "department": "/academics/departments/{slug}",
    "program": "/academics/programs/{slug}",
    "person": "/faculty/{slug}",
    "notice": "/notices/{slug}",
    "event": "/events/{slug}",
    "news": "/news/{slug}",
}

_COLLECTION_ROUTES: dict[str, str] = {
    "notice": "/notices",
    "event": "/events",
    "news": "/news",
}


def _canonical_generated_at(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise MigrationLedgerConfigurationError(
            "generated_at must be valid ISO-8601"
        ) from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise MigrationLedgerConfigurationError("generated_at must be timezone-aware")
    return parsed.isoformat().replace("+00:00", "Z")


def _source_status(row: sqlite3.Row) -> str:
    parts = [f"crawl_state={row['crawl_state']}"]
    if row["http_status"] is not None:
        parts.append(f"http_status={row['http_status']}")
    if row["error_code"]:
        parts.append(f"error_code={row['error_code']}")
    return ";".join(parts)


def _is_bit_subdomain(host: str) -> bool:
    host = host.casefold().rstrip(".")
    return host == "bitmesra.ac.in" or host.endswith(".bitmesra.ac.in")


def _in_scope(row: sqlite3.Row) -> bool:
    classification = row["classification"]
    if classification in _INCLUDED_CLASSIFICATIONS:
        return True
    # Gate-3 deliberately classified disallowed BIT subdomains as OTHER. They
    # remain explicit service/review evidence rather than silently disappearing.
    return classification == "other" and _is_bit_subdomain(row["host"])


def _entity_index(snapshot: dict[str, Any]) -> dict[str, tuple[EntityRef, ...]]:
    entities = snapshot.get("entities")
    if not isinstance(entities, dict):
        raise MigrationLedgerDataError(
            "normalized snapshot must contain an entities object"
        )

    refs: dict[str, list[EntityRef]] = defaultdict(list)
    seen_ids: set[str] = set()
    for collection in sorted(entities):
        items = entities[collection]
        if not isinstance(items, list):
            raise MigrationLedgerDataError(
                f"normalized snapshot collection {collection!r} is not an array"
            )
        for item in items:
            if not isinstance(item, dict):
                raise MigrationLedgerDataError(
                    f"normalized snapshot collection {collection!r} has invalid item"
                )
            entity_id = item.get("id")
            entity_type = item.get("entityType")
            slug = item.get("slug")
            provenance = item.get("provenance", [])
            if not all(
                isinstance(v, str) and v for v in (entity_id, entity_type, slug)
            ):
                raise MigrationLedgerDataError(
                    f"entity in {collection!r} lacks id/entityType/slug"
                )
            if entity_id in seen_ids:
                raise MigrationLedgerDataError(
                    f"duplicate normalized entity id: {entity_id}"
                )
            seen_ids.add(entity_id)
            if not isinstance(provenance, list):
                raise MigrationLedgerDataError(
                    f"entity {entity_id} provenance is not an array"
                )
            ref = EntityRef(entity_id=entity_id, entity_type=entity_type, slug=slug)
            for source in provenance:
                if not isinstance(source, dict):
                    continue
                source_url = source.get("sourceUrl")
                if isinstance(source_url, str) and source_url:
                    refs[source_url].append(ref)

    return {
        url: tuple(sorted(values, key=lambda ref: (ref.entity_type, ref.entity_id)))
        for url, values in refs.items()
    }


def _source_evidence(snapshot: dict[str, Any]) -> dict[str, str]:
    source = snapshot.get("sourceEvidence")
    if not isinstance(source, dict):
        raise MigrationLedgerDataError(
            "normalized snapshot must contain sourceEvidence"
        )
    run_id = source.get("runId")
    sha = source.get("evidenceManifestSha256")
    label = source.get("evidenceLabel")
    if not isinstance(run_id, str) or not run_id:
        raise MigrationLedgerDataError("sourceEvidence.runId is required")
    if not isinstance(sha, str) or not _SHA256_RE.fullmatch(sha):
        raise MigrationLedgerDataError(
            "sourceEvidence.evidenceManifestSha256 must be 64 hex"
        )
    result = {
        "runId": run_id,
        "evidenceManifestSha256": sha,
    }
    if isinstance(label, str) and label:
        result["evidenceLabel"] = label
    return result


def _redirect_destinations(
    connection: sqlite3.Connection,
) -> dict[int, tuple[str, ...]]:
    rows = connection.execute(
        "SELECT d.parent_url_id, u.normalized_url "
        "FROM discoveries AS d "
        "JOIN urls AS u ON u.id = d.url_id "
        "WHERE d.source_type = 'redirect_destination' "
        "AND d.parent_url_id IS NOT NULL "
        "ORDER BY d.parent_url_id, u.normalized_url"
    ).fetchall()
    grouped: dict[int, list[str]] = defaultdict(list)
    for parent_id, destination in rows:
        if destination not in grouped[parent_id]:
            grouped[parent_id].append(destination)
    return {key: tuple(values) for key, values in grouped.items()}


def _record_for_row(
    row: sqlite3.Row,
    *,
    entities: tuple[EntityRef, ...],
    redirect_destinations: tuple[str, ...],
) -> MigrationRecord:
    legacy_url = row["raw_url"]
    normalized = row["normalized_url"]
    source_status = _source_status(row)
    classification = row["classification"]
    crawl_state = row["crawl_state"]
    status = row["http_status"]
    error_code = row["error_code"]

    def make(
        action: str,
        reason: str,
        *,
        entity_id: str | None = None,
        target_route: str | None = None,
        review_status: str = "NOT_REQUIRED",
        review_notes: str | None = None,
    ) -> MigrationRecord:
        return MigrationRecord(
            legacy_url=legacy_url,
            normalized_legacy_url=normalized,
            source_status=source_status,
            entity_id=entity_id,
            action=action,
            target_route=target_route,
            reason=reason,
            duplicate_group_id=None,
            review_status=review_status,
            review_notes=review_notes,
        )

    if classification in {"protected_service", "external_service"}:
        return make(
            "EXTERNAL_SERVICE",
            "Crawler classification identifies an external/protected service; "
            "preserve it as an explicit external handoff rather than copying "
            "authenticated or third-party functionality.",
            target_route=normalized,
        )

    if classification == "other" and _is_bit_subdomain(row["host"]):
        return make(
            "REVIEW",
            "BIT subdomain was preserved outside approved crawl scope and needs "
            "a human service/migration decision.",
            review_status="PENDING",
            review_notes="No recursive subdomain crawl was performed.",
        )

    if status == 404 and crawl_state == "failed_terminal":
        return make(
            "BROKEN_LEGACY",
            "Gate-3 evidence records a terminal HTTP 404; preserve the dead "
            "legacy URL explicitly rather than silently deleting it.",
        )

    if status is not None and 300 <= status <= 399:
        if len(redirect_destinations) == 1:
            return make(
                "REDIRECT",
                "Gate-3 evidence records an HTTP redirect destination. The "
                "observed destination is retained for Gate-5 route review.",
                target_route=redirect_destinations[0],
                review_status="PENDING",
                review_notes=(
                    "Observed legacy redirect destination still requires final "
                    "new-route/cutover confirmation."
                ),
            )
        return make(
            "REVIEW",
            "Gate-3 evidence records an HTTP redirect but does not provide one "
            "unambiguous redirect destination.",
            review_status="PENDING",
        )

    if classification == "legacy_template_junk_candidate":
        return make(
            "REVIEW",
            "Evidence-based legacy template-junk candidate is quarantined; "
            "deletion or archival is never inferred automatically.",
            review_status="PENDING",
        )

    if classification == "document":
        return make(
            "REVIEW",
            "Public document is preserved as first-class evidence, but its "
            "final document route/archive policy requires Gate-5 review.",
            review_status="PENDING",
        )

    if crawl_state in {"review_required", "failed_retryable"}:
        detail = (
            f" Legacy crawler error_code={error_code}."
            if isinstance(error_code, str) and error_code
            else ""
        )
        return make(
            "REVIEW",
            "Legacy page did not reach a clean fetched state and requires "
            f"migration review.{detail}",
            review_status="PENDING",
        )

    if crawl_state != "fetched":
        return make(
            "REVIEW",
            "Legacy page is in a non-fetched crawler state that has no safe "
            "automatic migration disposition.",
            review_status="PENDING",
        )

    if not entities:
        return make(
            "REVIEW",
            "Fetched legacy page has no normalized entity mapping in the "
            "provided snapshot and must not be silently dropped.",
            review_status="PENDING",
        )

    entity_types = {ref.entity_type for ref in entities}
    if len(entities) == 1:
        ref = entities[0]
        route_template = _SINGLE_ENTITY_ROUTES.get(ref.entity_type)
        if route_template is not None:
            return make(
                "MIGRATE",
                "Exactly one normalized specialized entity is linked by source "
                "provenance; proposed clean route is deterministic from its "
                "entity type and slug.",
                entity_id=ref.entity_id,
                target_route=route_template.format(slug=ref.slug),
                review_status="PENDING",
                review_notes="Automated Gate-5 mapping awaits human route review.",
            )

    if len(entity_types) == 1:
        entity_type = next(iter(entity_types))
        collection_route = _COLLECTION_ROUTES.get(entity_type)
        if collection_route is not None:
            return make(
                "MIGRATE",
                "Legacy listing page maps to multiple normalized entities of "
                f"type {entity_type}; proposed target is the collection route.",
                target_route=collection_route,
                review_status="PENDING",
                review_notes=(
                    "Collection mapping is source-backed but awaits human "
                    "Gate-5 route review."
                ),
            )

    return make(
        "REVIEW",
        "Normalized content exists, but a safe one-to-one or reviewed "
        "collection route cannot be inferred without IA/editorial review.",
        review_status="PENDING",
        review_notes=(
            "Entity types linked by source provenance: "
            + ", ".join(sorted(entity_types))
        ),
    )


class MigrationLedgerGenerator:
    """Generate CONTRACT-004-shaped records from read-only evidence."""

    def __init__(self, config: MigrationLedgerConfig) -> None:
        self.config = config

    def _validate(self) -> str:
        if not self.config.db_path.is_file():
            raise MigrationLedgerConfigurationError(
                f"database path is not a file: {self.config.db_path}"
            )
        if not self.config.normalized_snapshot_path.is_file():
            raise MigrationLedgerConfigurationError(
                "normalized snapshot path is not a file"
            )
        if self.config.output_path.exists() and not self.config.overwrite:
            raise MigrationLedgerConfigurationError(
                "output path already exists; pass overwrite explicitly"
            )
        if self.config.output_path.exists() and self.config.output_path.is_dir():
            raise MigrationLedgerConfigurationError(
                "output path must be a JSON file, not a directory"
            )
        return _canonical_generated_at(self.config.generated_at)

    def generate(self) -> dict[str, Any]:
        generated_at = self._validate()
        try:
            snapshot = json.loads(
                self.config.normalized_snapshot_path.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError) as exc:
            raise MigrationLedgerDataError(
                f"failed to read normalized snapshot: {exc}"
            ) from exc
        if not isinstance(snapshot, dict):
            raise MigrationLedgerDataError("normalized snapshot must be a JSON object")

        source_evidence = _source_evidence(snapshot)
        entity_index = _entity_index(snapshot)

        resolved_db = self.config.db_path.resolve()
        connection = sqlite3.connect(
            f"file:{resolved_db.as_posix()}?mode=ro",
            uri=True,
            autocommit=True,
        )
        connection.row_factory = sqlite3.Row
        try:
            redirects = _redirect_destinations(connection)
            rows = connection.execute(
                "SELECT id, raw_url, normalized_url, host, classification, "
                "crawl_state, http_status, error_code "
                "FROM urls ORDER BY normalized_url ASC, id ASC"
            ).fetchall()

            records: list[MigrationRecord] = []
            seen_normalized: set[str] = set()
            for row in rows:
                if not _in_scope(row):
                    continue
                normalized = row["normalized_url"]
                if normalized in seen_normalized:
                    raise MigrationLedgerDataError(
                        "duplicate normalized legacy URL in source registry: "
                        f"{normalized}"
                    )
                seen_normalized.add(normalized)
                records.append(
                    _record_for_row(
                        row,
                        entities=entity_index.get(normalized, ()),
                        redirect_destinations=redirects.get(row["id"], ()),
                    )
                )
        finally:
            connection.close()

        payload = {
            "ledgerSchemaVersion": 1,
            "generatedAt": generated_at,
            "sourceEvidence": source_evidence,
            "records": [record.to_dict() for record in records],
        }
        return payload

    def write(self) -> Path:
        payload = self.generate()
        output = self.config.output_path
        output.parent.mkdir(parents=True, exist_ok=True)
        serialized = (
            json.dumps(
                payload,
                indent=2,
                sort_keys=True,
                ensure_ascii=False,
            )
            + "\n"
        )

        fd, temp_name = tempfile.mkstemp(
            prefix=f".{output.name}.",
            suffix=".tmp",
            dir=output.parent,
        )
        temp = Path(temp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(serialized)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, output)
        finally:
            if temp.exists():
                temp.unlink()
        return output


__all__ = ["MigrationLedgerGenerator"]

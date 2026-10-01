"""Deterministic, fully offline normalized snapshot exporter (CRAWL-025)."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bit_crawler.extractors import (
    ExtractionFrameworkError,
    ExtractionReviewState,
    ExtractionSource,
)
from bit_crawler.normalized_export.dispatcher import ExtractorDispatcher
from bit_crawler.normalized_export.errors import (
    ConfigurationError,
    DuplicateEntityIdError,
    EvidenceInvariantError,
    OutputPublicationError,
)
from bit_crawler.normalized_export.models import (
    COLLECTION_NAMES,
    COMPATIBILITY_CONTRACT_VERSION,
    COMPATIBILITY_MIN_READER_CONTRACT_VERSION,
    COMPATIBILITY_MIN_READER_SNAPSHOT_SCHEMA_VERSION,
    COMPATIBILITY_SNAPSHOT_SCHEMA_VERSION,
    ENTITY_TYPE_TO_COLLECTION,
    GENERATOR_ID,
    GENERATOR_VERSION,
    SNAPSHOT_KIND,
    SNAPSHOT_SCHEMA_VERSION,
    SOURCE_INTEGRITY_POLICY_STRICT,
    VALID_SOURCE_INTEGRITY_POLICIES,
    NormalizedExportConfig,
    ReviewItem,
)
from bit_crawler.snapshots.store import (
    RUN_ID_PATTERN,
    SnapshotIntegrityError,
    SnapshotStore,
)

_SHA256_HEX_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def dump_canonical_json(data: Any) -> str:
    """Format data as canonical UTF-8 JSON with indent=2, sort_keys=True."""
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def parse_and_canonicalize_generated_at(value: str) -> tuple[str, datetime]:
    """Validate timezone-aware ISO-8601; return (canonical_str, dt)."""
    if not isinstance(value, str) or not value.strip():
        raise ConfigurationError("generated_at must be a non-empty ISO-8601 string")
    try:
        dt = datetime.fromisoformat(value)
    except Exception as exc:
        raise ConfigurationError(
            f"Invalid generated_at timestamp {value!r}: {exc}"
        ) from exc

    if dt.tzinfo is None:
        raise ConfigurationError(
            f"generated_at must be timezone-aware; got naive timestamp {value!r}"
        )

    utc_dt = dt.astimezone(UTC)
    # Canonicalize to UTC Z format
    # If microseconds are present, include them, else standard %Y-%m-%dT%H:%M:%SZ
    if utc_dt.microsecond:
        canonical_str = utc_dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    else:
        canonical_str = utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    return canonical_str, utc_dt


def sanitize_error_message(msg: str, forbidden_strings: list[str] | None = None) -> str:
    """Sanitize error message removing tracebacks and local file paths."""
    first_line = msg.strip().splitlines()[0] if msg.strip() else "Extraction error"
    if forbidden_strings:
        for s in forbidden_strings:
            if s:
                first_line = first_line.replace(s, "<path>")
    first_line = re.sub(r"[A-Za-z]:\\[^\s'\"]+", "<path>", first_line)
    first_line = re.sub(
        r"/(?:home|tmp|usr|var|etc|opt|private)/[^\s'\"]+", "<path>", first_line
    )
    first_line = re.sub(r"<path>[/\\].*", "<path>", first_line)
    return first_line[:300]


def is_html_media_type(content_type: str | None) -> bool:
    """Return True if the primary media type is text/html or application/xhtml+xml."""
    if not content_type:
        return False
    primary = content_type.split(";")[0].strip().lower()
    return primary in ("text/html", "application/xhtml+xml")


class NormalizedExporter:
    """Deterministic offline exporter creating v2 normalized public-content snapshot."""

    def __init__(self, config: NormalizedExportConfig) -> None:
        self.config = config
        self._validate_config()
        self.dispatcher = ExtractorDispatcher()

    def _validate_config(self) -> None:
        if self.config.source_integrity_policy not in VALID_SOURCE_INTEGRITY_POLICIES:
            policy = self.config.source_integrity_policy
            raise ConfigurationError(
                f"Invalid source_integrity_policy: {policy!r}. "
                f"Must be one of {sorted(VALID_SOURCE_INTEGRITY_POLICIES)!r}."
            )

        db_path = Path(self.config.db_path)
        if not db_path.exists():
            raise ConfigurationError(f"Database path does not exist: {db_path}")
        if not db_path.is_file():
            raise ConfigurationError(f"Database path is not a file: {db_path}")

        storage_root = Path(self.config.storage_root)
        if not storage_root.exists():
            raise ConfigurationError(f"Storage root does not exist: {storage_root}")
        if not storage_root.is_dir():
            raise ConfigurationError(f"Storage root is not a directory: {storage_root}")

        if not RUN_ID_PATTERN.match(self.config.run_id):
            raise ConfigurationError(f"Invalid run_id: {self.config.run_id!r}")

        run_dir = storage_root / self.config.run_id
        if not run_dir.exists() or not run_dir.is_dir():
            raise ConfigurationError(
                f"Storage root does not contain requested run directory: {run_dir}"
            )

        if not _SHA256_HEX_RE.match(self.config.evidence_manifest_sha256):
            raise ConfigurationError(
                f"evidence_manifest_sha256 must be exactly 64 hex characters: "
                f"{self.config.evidence_manifest_sha256!r}"
            )

        if self.config.snapshot_version < 1:
            raise ConfigurationError(
                f"snapshot_version must be a positive integer >= 1; "
                f"got {self.config.snapshot_version}"
            )

        # Check output directory and target files
        output_dir = Path(self.config.output_dir)
        target_files = [
            output_dir / "normalized-snapshot-v2.json",
            output_dir / "normalization-review.json",
            output_dir / "normalization-summary.json",
        ]
        if not self.config.overwrite:
            existing = [f for f in target_files if f.exists()]
            if existing:
                names = ", ".join(f.name for f in existing)
                raise ConfigurationError(
                    f"Target output file(s) exist in {output_dir} "
                    f"and overwrite is False: {names}"
                )

    def export(self) -> dict[str, Path]:
        """Execute the deterministic export and atomically write output files."""
        canonical_generated_at, generated_at_dt = parse_and_canonicalize_generated_at(
            self.config.generated_at
        )
        canonical_manifest_sha = self.config.evidence_manifest_sha256.lower()

        # Connect to SQLite in read-only mode
        db_resolved = Path(self.config.db_path).resolve()
        db_uri = f"file:{db_resolved.as_posix()}?mode=ro"
        try:
            conn = sqlite3.connect(db_uri, uri=True, autocommit=True)
            conn.row_factory = sqlite3.Row
        except Exception as exc:
            raise ConfigurationError(
                f"Failed to open database read-only: {exc}"
            ) from exc

        store = SnapshotStore(self.config.storage_root, run_id=self.config.run_id)

        entities: dict[str, list[dict[str, Any]]] = {
            col: [] for col in COLLECTION_NAMES
        }
        review_items: list[ReviewItem] = []
        seen_entity_ids: set[str] = set()

        eligible_fetched_html = 0
        successful_sources = 0
        failed_sources = 0
        extractor_counts: dict[str, int] = {}
        review_reason_counts: dict[str, int] = {}

        forbidden_redact_strings = [
            str(db_resolved),
            str(Path(self.config.storage_root).resolve()),
            str(Path(self.config.output_dir).resolve()),
        ]

        try:
            # Query all fetched rows deterministically
            cursor = conn.execute(
                "SELECT id, normalized_url, path, query, content_type, content_hash "
                "FROM urls "
                "WHERE crawl_state = 'fetched' "
                "ORDER BY normalized_url ASC, id ASC"
            )
            rows = cursor.fetchall()

            for row in rows:
                url_id = row["id"]
                normalized_url = row["normalized_url"]
                content_type = row["content_type"]
                content_hash = row["content_hash"]

                # Check if this row is HTML
                if not is_html_media_type(content_type):
                    continue

                eligible_fetched_html += 1

                # Validate content hash
                if not content_hash or not _SHA256_HEX_RE.match(content_hash):
                    raise EvidenceInvariantError(
                        f"Fetched HTML row {url_id} ({normalized_url}) has missing or "
                        f"invalid content_hash: {content_hash!r}"
                    )

                # Retrieve raw bytes through SnapshotStore
                try:
                    raw_bytes = store.get_body(content_hash, run_id=self.config.run_id)
                except (FileNotFoundError, SnapshotIntegrityError) as exc:
                    if (
                        self.config.source_integrity_policy
                        == SOURCE_INTEGRITY_POLICY_STRICT
                    ):
                        message = (
                            "Failed to retrieve or verify snapshot body for "
                            f"row {url_id} hash {content_hash}: {exc}"
                        )
                        raise EvidenceInvariantError(message) from exc
                    review_items.append(
                        ReviewItem(
                            source_url=normalized_url,
                            source_snapshot_id=content_hash,
                            source_sha256=content_hash,
                            extractor_id="snapshot-integrity",
                            status="source_integrity_error",
                            error_type=type(exc).__name__,
                            error_message=sanitize_error_message(
                                str(exc), forbidden_redact_strings
                            ),
                        )
                    )
                    failed_sources += 1
                    review_reason_counts["source_integrity_error"] = (
                        review_reason_counts.get("source_integrity_error", 0) + 1
                    )
                    continue

                # Dispatch
                target = self.dispatcher.resolve(normalized_url)
                extractor_counts[target.extractor_id] = (
                    extractor_counts.get(target.extractor_id, 0) + 1
                )

                source = ExtractionSource(
                    source_url=normalized_url,
                    source_snapshot_id=content_hash,
                    source_sha256=content_hash,
                    raw_html=raw_bytes,
                    route_family=target.route_family,
                )

                if not target.is_batch:
                    # Single extractor
                    try:
                        result = self.dispatcher.single_registry.extract(
                            target.extractor_id,
                            source,
                            extracted_at=generated_at_dt,
                        )
                    except ExtractionFrameworkError as exc:
                        # Known extraction error: record review item and continue
                        review_items.append(
                            ReviewItem(
                                source_url=normalized_url,
                                source_snapshot_id=content_hash,
                                source_sha256=content_hash,
                                extractor_id=target.extractor_id,
                                status="extraction_error",
                                error_type=type(exc).__name__,
                                error_message=sanitize_error_message(
                                    str(exc), forbidden_redact_strings
                                ),
                            )
                        )
                        failed_sources += 1
                        continue

                    # Success
                    successful_sources += 1
                    contract_entity = result.to_contract_dict()
                    entity_id = contract_entity.get("id")
                    if not entity_id or not isinstance(entity_id, str):
                        raise EvidenceInvariantError(
                            f"Extracted entity from {normalized_url} "
                            "is missing a string id"
                        )

                    if entity_id in seen_entity_ids:
                        raise DuplicateEntityIdError(
                            f"Duplicate entity ID detected: {entity_id!r}"
                        )
                    seen_entity_ids.add(entity_id)

                    entity_type_str = result.entity_type.value
                    collection_name = ENTITY_TYPE_TO_COLLECTION.get(entity_type_str)
                    if not collection_name:
                        raise EvidenceInvariantError(
                            f"Unknown entity type emitted: {entity_type_str!r}"
                        )
                    entities[collection_name].append(contract_entity)

                    if result.review_state == ExtractionReviewState.REVIEW_REQUIRED:
                        for reason in result.review_reasons:
                            review_reason_counts[reason] = (
                                review_reason_counts.get(reason, 0) + 1
                            )
                        review_items.append(
                            ReviewItem(
                                source_url=normalized_url,
                                source_snapshot_id=content_hash,
                                source_sha256=content_hash,
                                extractor_id=target.extractor_id,
                                status="review_required",
                                entity_id=entity_id,
                                entity_type=entity_type_str,
                                confidence=result.confidence.value,
                                review_reasons=list(result.review_reasons),
                            )
                        )

                else:
                    # Batch extractor
                    try:
                        results = self.dispatcher.batch_registry.extract_many(
                            target.extractor_id,
                            source,
                            extracted_at=generated_at_dt,
                        )
                    except ExtractionFrameworkError as exc:
                        review_items.append(
                            ReviewItem(
                                source_url=normalized_url,
                                source_snapshot_id=content_hash,
                                source_sha256=content_hash,
                                extractor_id=target.extractor_id,
                                status="extraction_error",
                                error_type=type(exc).__name__,
                                error_message=sanitize_error_message(
                                    str(exc), forbidden_redact_strings
                                ),
                            )
                        )
                        failed_sources += 1
                        continue

                    successful_sources += 1
                    if len(results) == 0:
                        reason = "batch_extractor_produced_zero_entities"
                        review_reason_counts[reason] = (
                            review_reason_counts.get(reason, 0) + 1
                        )
                        review_items.append(
                            ReviewItem(
                                source_url=normalized_url,
                                source_snapshot_id=content_hash,
                                source_sha256=content_hash,
                                extractor_id=target.extractor_id,
                                status="no_entities_extracted",
                                reason=reason,
                            )
                        )
                    else:
                        for res in results:
                            contract_ent = res.to_contract_dict()
                            ent_id = contract_ent.get("id")
                            if not ent_id or not isinstance(ent_id, str):
                                raise EvidenceInvariantError(
                                    f"Extracted entity from batch {normalized_url} "
                                    "is missing an id"
                                )
                            if ent_id in seen_entity_ids:
                                raise DuplicateEntityIdError(
                                    f"Duplicate entity ID detected: {ent_id!r}"
                                )
                            seen_entity_ids.add(ent_id)

                            ent_type_str = res.entity_type.value
                            col_name = ENTITY_TYPE_TO_COLLECTION.get(ent_type_str)
                            if not col_name:
                                raise EvidenceInvariantError(
                                    "Unknown entity type emitted in batch: "
                                    f"{ent_type_str!r}"
                                )
                            entities[col_name].append(contract_ent)

                            if (
                                res.review_state
                                == ExtractionReviewState.REVIEW_REQUIRED
                            ):
                                for reason in res.review_reasons:
                                    review_reason_counts[reason] = (
                                        review_reason_counts.get(reason, 0) + 1
                                    )
                                review_items.append(
                                    ReviewItem(
                                        source_url=normalized_url,
                                        source_snapshot_id=content_hash,
                                        source_sha256=content_hash,
                                        extractor_id=target.extractor_id,
                                        status="review_required",
                                        entity_id=ent_id,
                                        entity_type=ent_type_str,
                                        confidence=res.confidence.value,
                                        review_reasons=list(res.review_reasons),
                                    )
                                )

        finally:
            conn.close()

        # Deterministic sorting
        for col_name in COLLECTION_NAMES:
            entities[col_name].sort(key=lambda item: str(item.get("id", "")))

        sorted_review_items = sorted(review_items, key=lambda item: item.sort_key())

        # Build Main Snapshot
        source_evidence: dict[str, Any] = {
            "runId": self.config.run_id,
            "evidenceManifestSha256": canonical_manifest_sha,
        }
        if self.config.evidence_label:
            source_evidence["evidenceLabel"] = self.config.evidence_label

        main_snapshot: dict[str, Any] = {
            "snapshotKind": SNAPSHOT_KIND,
            "snapshotVersion": self.config.snapshot_version,
            "schemaVersion": SNAPSHOT_SCHEMA_VERSION,
            "generatedAt": canonical_generated_at,
            "generator": {
                "id": GENERATOR_ID,
                "version": GENERATOR_VERSION,
            },
            "sourceEvidence": source_evidence,
            "compatibility": {
                "contractVersion": COMPATIBILITY_CONTRACT_VERSION,
                "minimumReaderContractVersion": (
                    COMPATIBILITY_MIN_READER_CONTRACT_VERSION
                ),
                "snapshotSchemaVersion": COMPATIBILITY_SNAPSHOT_SCHEMA_VERSION,
                "minimumReaderSnapshotSchemaVersion": (
                    COMPATIBILITY_MIN_READER_SNAPSHOT_SCHEMA_VERSION
                ),
            },
            "entities": entities,
        }

        # Build Review Sidecar
        review_sidecar: dict[str, Any] = {
            "reviewSchemaVersion": 1,
            "generatedAt": canonical_generated_at,
            "runId": self.config.run_id,
            "items": [item.to_dict() for item in sorted_review_items],
        }

        # Build Summary Sidecar
        review_status_counts = {
            "review_required": sum(
                1 for it in sorted_review_items if it.status == "review_required"
            ),
            "extraction_error": sum(
                1 for it in sorted_review_items if it.status == "extraction_error"
            ),
            "no_entities_extracted": sum(
                1 for it in sorted_review_items if it.status == "no_entities_extracted"
            ),
            "source_integrity_error": sum(
                1 for it in sorted_review_items if it.status == "source_integrity_error"
            ),
        }
        sources_with_review = len({it.source_url for it in sorted_review_items})

        entity_counts = {col: len(entities[col]) for col in COLLECTION_NAMES}
        empty_collections = [col for col in COLLECTION_NAMES if len(entities[col]) == 0]

        summary_sidecar: dict[str, Any] = {
            "summarySchemaVersion": 1,
            "generatedAt": canonical_generated_at,
            "runId": self.config.run_id,
            "sourceCounts": {
                "eligibleFetchedHtml": eligible_fetched_html,
                "successfulSources": successful_sources,
                "failedSources": failed_sources,
                "sourcesWithReviewItems": sources_with_review,
            },
            "entityCounts": entity_counts,
            "extractorCounts": {
                k: extractor_counts[k] for k in sorted(extractor_counts.keys())
            },
            "reviewStatusCounts": review_status_counts,
            "reviewReasonCounts": {
                k: review_reason_counts[k] for k in sorted(review_reason_counts.keys())
            },
            "emptyCollections": empty_collections,
        }

        # Atomic Publication
        output_dir = Path(self.config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        target_files = {
            "snapshot": output_dir / "normalized-snapshot-v2.json",
            "review": output_dir / "normalization-review.json",
            "summary": output_dir / "normalization-summary.json",
        }

        # Pre-check overwrite again
        if not self.config.overwrite:
            existing = [f for f in target_files.values() if f.exists()]
            if existing:
                names = ", ".join(f.name for f in existing)
                raise ConfigurationError(
                    f"Target output file(s) exist in {output_dir} "
                    f"and overwrite is False: {names}"
                )

        temp_files: list[Path] = []
        backup_map: dict[Path, Path] = {}
        published: list[Path] = []

        try:
            token = uuid.uuid4().hex[:8]
            payloads = {
                "snapshot": dump_canonical_json(main_snapshot),
                "review": dump_canonical_json(review_sidecar),
                "summary": dump_canonical_json(summary_sidecar),
            }

            temp_map: dict[str, Path] = {}
            for key, target_path in target_files.items():
                temp_path = (
                    output_dir / f".tmp_{target_path.name}.{os.getpid()}.{token}"
                )
                temp_files.append(temp_path)
                temp_path.write_text(payloads[key], encoding="utf-8")
                temp_map[key] = temp_path

            # If overwrite=True, preserve existing targets into backup files
            for target_path in target_files.values():
                if target_path.exists():
                    backup_path = (
                        output_dir / f".bak_{target_path.name}.{os.getpid()}.{token}"
                    )
                    os.replace(target_path, backup_path)
                    backup_map[target_path] = backup_path

            # Atomic replace of all targets
            for key, target_path in target_files.items():
                os.replace(temp_map[key], target_path)
                published.append(target_path)

            # All replacements succeeded; remove backups
            for backup_path in backup_map.values():
                try:
                    if backup_path.exists():
                        backup_path.unlink()
                except OSError:
                    pass

        except Exception as exc:
            # Transaction rollback:
            # 1. Remove any newly published files
            for p in published:
                try:
                    if p.exists():
                        p.unlink()
                except OSError:
                    pass
            # 2. Restore prior targets from backup
            for target_path, backup_path in backup_map.items():
                try:
                    if backup_path.exists():
                        os.replace(backup_path, target_path)
                except OSError:
                    pass
            # 3. Clean up any remaining temp files
            for tf in temp_files:
                try:
                    if tf.exists():
                        tf.unlink()
                except OSError:
                    pass
            raise OutputPublicationError(
                f"Failed to publish export outputs: {exc}"
            ) from exc

        return target_files

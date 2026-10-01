"""Deterministic offline normalized snapshot exporter package (CRAWL-025)."""

from __future__ import annotations

from bit_crawler.normalized_export.dispatcher import (
    DispatchTarget,
    ExtractorDispatcher,
    extract_route_family,
)
from bit_crawler.normalized_export.errors import (
    ConfigurationError,
    DuplicateEntityIdError,
    EvidenceInvariantError,
    NormalizedExportError,
    OutputPublicationError,
)
from bit_crawler.normalized_export.exporter import (
    NormalizedExporter,
    dump_canonical_json,
    parse_and_canonicalize_generated_at,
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
    SOURCE_INTEGRITY_POLICY_REVIEW,
    SOURCE_INTEGRITY_POLICY_STRICT,
    VALID_SOURCE_INTEGRITY_POLICIES,
    NormalizedExportConfig,
    ReviewItem,
)

__all__ = [
    "COLLECTION_NAMES",
    "COMPATIBILITY_CONTRACT_VERSION",
    "COMPATIBILITY_MIN_READER_CONTRACT_VERSION",
    "COMPATIBILITY_MIN_READER_SNAPSHOT_SCHEMA_VERSION",
    "COMPATIBILITY_SNAPSHOT_SCHEMA_VERSION",
    "ConfigurationError",
    "DispatchTarget",
    "DuplicateEntityIdError",
    "ENTITY_TYPE_TO_COLLECTION",
    "EvidenceInvariantError",
    "ExtractorDispatcher",
    "GENERATOR_ID",
    "GENERATOR_VERSION",
    "NormalizedExportConfig",
    "NormalizedExportError",
    "NormalizedExporter",
    "OutputPublicationError",
    "ReviewItem",
    "SNAPSHOT_KIND",
    "SNAPSHOT_SCHEMA_VERSION",
    "SOURCE_INTEGRITY_POLICY_REVIEW",
    "SOURCE_INTEGRITY_POLICY_STRICT",
    "VALID_SOURCE_INTEGRITY_POLICIES",
    "dump_canonical_json",
    "extract_route_family",
    "parse_and_canonicalize_generated_at",
]

"""Deterministic in-memory batch extractor registry (CRAWL-022)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from bit_crawler.extractors.errors import (
    DuplicateExtractorError,
    ExtractionContractError,
    ExtractorNotFoundError,
    InvalidExtractorError,
)
from bit_crawler.extractors.models import (
    EntityType,
    ExtractionResult,
    ExtractionSource,
    SourceProvenance,
)
from bit_crawler.extractors.protocol import BatchExtractorProtocol


def validate_result_integrity(
    result: Any,
    *,
    extractor_id: str,
    extractor_version: str,
    entity_type: EntityType,
    source: ExtractionSource,
) -> None:
    """Validate output contracts, entity_type, and provenance for a single result."""
    if not isinstance(result, ExtractionResult):
        raise ExtractionContractError(
            f"Extractor {extractor_id!r} returned invalid result type: "
            f"{type(result).__name__}"
        )

    if result.entity_type != entity_type:
        raise ExtractionContractError(
            f"Extraction result entity_type {result.entity_type.value!r} does not "
            f"match registered extractor entity_type "
            f"{entity_type.value!r}"
        )

    provenance_list = result.entity.get("provenance", [])
    if (
        not isinstance(provenance_list, Sequence)
        or isinstance(provenance_list, (str, bytes))
        or len(provenance_list) == 0
    ):
        raise ExtractionContractError(
            f"Extraction result from extractor {extractor_id!r} has empty provenance"
        )

    for idx, entry in enumerate(provenance_list):
        if isinstance(entry, SourceProvenance):
            prov_extractor_id = entry.extractor_id
            prov_extractor_version = entry.extractor_version
            prov_source_url = entry.source_url
            prov_snapshot_id = entry.source_snapshot_id
            prov_sha256 = entry.source_sha256
        elif isinstance(entry, Mapping):
            prov_extractor_id = entry.get("extractorId")
            prov_extractor_version = entry.get("extractorVersion")
            prov_source_url = entry.get("sourceUrl")
            prov_snapshot_id = entry.get("sourceSnapshotId")
            prov_sha256 = entry.get("sourceSha256")
        else:
            raise ExtractionContractError(
                f"Provenance record at index {idx} has invalid format: "
                f"{type(entry).__name__}"
            )

        if prov_extractor_id != extractor_id:
            raise ExtractionContractError(
                f"Provenance extractorId {prov_extractor_id!r} does not match "
                f"registered extractor {extractor_id!r}"
            )
        if prov_extractor_version != extractor_version:
            raise ExtractionContractError(
                f"Provenance extractorVersion {prov_extractor_version!r} does not "
                f"match registered extractor version "
                f"{extractor_version!r}"
            )
        if prov_source_url != source.source_url:
            raise ExtractionContractError(
                "Provenance sourceUrl does not match input source_url"
            )
        if prov_snapshot_id != source.source_snapshot_id:
            raise ExtractionContractError(
                "Provenance sourceSnapshotId does not match input source_snapshot_id"
            )
        if prov_sha256 != source.source_sha256:
            raise ExtractionContractError(
                "Provenance sourceSha256 does not match input source_sha256"
            )


class BatchExtractorRegistry:
    """Deterministic, in-memory registry for batch content extractors.

    Maintains batch extractors in deterministic registration order (insertion order)
    without global singleton state. Validates extractor protocol compliance upon
    registration and enforces contract/provenance integrity upon extraction.
    """

    def __init__(self) -> None:
        self._extractors: dict[str, BatchExtractorProtocol] = {}

    def register(self, extractor: Any) -> None:
        """Register an extractor conforming to BatchExtractorProtocol.

        Extractors are stored in deterministic registration order.

        Args:
            extractor: Object implementing BatchExtractorProtocol.

        Raises:
            InvalidExtractorError: If metadata or methods are invalid or missing.
            DuplicateExtractorError: If extractor_id is already registered.
        """
        try:
            extractor_id = getattr(extractor, "extractor_id", None)
            extractor_version = getattr(extractor, "extractor_version", None)
            entity_type = getattr(extractor, "entity_type", None)
            extract_many_fn = getattr(extractor, "extract_many", None)
        except Exception as err:
            raise InvalidExtractorError(
                f"Failed to inspect extractor attributes: {err}"
            ) from err

        if not isinstance(extractor_id, str) or not extractor_id.strip():
            raise InvalidExtractorError("extractor_id must be a non-empty string")
        if not isinstance(extractor_version, str) or not extractor_version.strip():
            raise InvalidExtractorError("extractor_version must be a non-empty string")
        if not isinstance(entity_type, EntityType):
            raise InvalidExtractorError(
                f"entity_type must be an EntityType enum instance, got {entity_type!r}"
            )
        if not callable(extract_many_fn):
            raise InvalidExtractorError(
                "extractor must implement a callable extract_many method"
            )

        if extractor_id in self._extractors:
            raise DuplicateExtractorError(
                f"Extractor with ID {extractor_id!r} is already registered"
            )

        self._extractors[extractor_id] = extractor

    def get(self, extractor_id: str) -> BatchExtractorProtocol:
        """Retrieve a registered batch extractor by ID.

        Args:
            extractor_id: Non-empty identifier of the extractor.

        Returns:
            The registered BatchExtractorProtocol instance.

        Raises:
            ExtractorNotFoundError: If no extractor is registered with extractor_id.
        """
        if not isinstance(extractor_id, str) or not extractor_id.strip():
            raise ExtractorNotFoundError("extractor_id must be a non-empty string")
        if extractor_id not in self._extractors:
            raise ExtractorNotFoundError(
                f"Extractor {extractor_id!r} not found in registry"
            )
        return self._extractors[extractor_id]

    def all(self) -> list[BatchExtractorProtocol]:
        """Return all registered batch extractors in deterministic order."""
        return list(self._extractors.values())

    def list_ids(self) -> list[str]:
        """Return all registered batch extractor IDs in deterministic order."""
        return list(self._extractors.keys())

    def __len__(self) -> int:
        return len(self._extractors)

    def __contains__(self, extractor_id: str) -> bool:
        return extractor_id in self._extractors

    def extract_many(
        self,
        extractor_id: str,
        source: ExtractionSource,
        *,
        extracted_at: datetime,
    ) -> tuple[ExtractionResult, ...]:
        """Delegate batch extraction to a specific registered batch extractor.

        Validates output contracts, entity_type, and provenance for each result.

        Args:
            extractor_id: Exact identifier of the target batch extractor.
            source: Immutable raw extraction input.
            extracted_at: Caller-provided timezone-aware timestamp.

        Returns:
            A tuple of validated ExtractionResult instances.

        Raises:
            ExtractorNotFoundError: If extractor_id is unknown.
            ExtractionContractError: If output violates invariants or provenance.
        """
        extractor = self.get(extractor_id)
        results = extractor.extract_many(source, extracted_at=extracted_at)

        if not isinstance(results, tuple):
            raise ExtractionContractError(
                f"Extractor {extractor_id!r} returned invalid result type: "
                f"{type(results).__name__}; expected tuple"
            )

        for result in results:
            validate_result_integrity(
                result,
                extractor_id=extractor.extractor_id,
                extractor_version=extractor.extractor_version,
                entity_type=extractor.entity_type,
                source=source,
            )

        return results

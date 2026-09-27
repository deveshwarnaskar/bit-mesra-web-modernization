"""Extractor protocol and base class for extractor framework (CRAWL-018)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Protocol, runtime_checkable

from bit_crawler.extractors.models import (
    EntityType,
    ExtractionResult,
    ExtractionSource,
    SourceProvenance,
    VerificationState,
    build_source_provenance,
)


@runtime_checkable
class ExtractorProtocol(Protocol):
    """Runtime-checkable protocol defining the interface for all extractors."""

    @property
    def extractor_id(self) -> str:
        """Non-empty unique identifier for this extractor."""
        ...

    @property
    def extractor_version(self) -> str:
        """Non-empty semantic or build version for this extractor."""
        ...

    @property
    def entity_type(self) -> EntityType:
        """Canonical EntityType handled by this extractor."""
        ...

    def extract(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> ExtractionResult:
        """Extract a normalized entity from the raw extraction source.

        Args:
            source: Raw immutable extraction source evidence.
            extracted_at: Timezone-aware timestamp provided by the caller.

        Returns:
            An immutable ExtractionResult containing the normalized entity payload.
        """
        ...


class BaseExtractor(ABC):
    """Reusable abstract base class for extractors reducing provenance boilerplate.

    Subclasses must define extractor_id, extractor_version, entity_type,
    and implement extract(). BaseExtractor does not parse HTML, does not guess content,
    and does not implement route extraction.
    """

    @property
    @abstractmethod
    def extractor_id(self) -> str:
        """Non-empty unique identifier for this extractor."""
        ...

    @property
    @abstractmethod
    def extractor_version(self) -> str:
        """Non-empty semantic or build version for this extractor."""
        ...

    @property
    @abstractmethod
    def entity_type(self) -> EntityType:
        """Canonical EntityType handled by this extractor."""
        ...

    def build_provenance(
        self,
        source: ExtractionSource,
        *,
        extracted_at: datetime,
        verification: VerificationState = VerificationState.AUTOMATIC,
    ) -> SourceProvenance:
        """Build a SourceProvenance record bound to this extractor's metadata."""
        return build_source_provenance(
            source=source,
            extracted_at=extracted_at,
            extractor_id=self.extractor_id,
            extractor_version=self.extractor_version,
            verification=verification,
        )

    @abstractmethod
    def extract(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> ExtractionResult:
        """Extract normalized entity from source. Must be implemented by subclass."""
        ...


@runtime_checkable
class BatchExtractorProtocol(Protocol):
    """Runtime-checkable protocol defining the interface for batch extractors."""

    @property
    def extractor_id(self) -> str:
        """Non-empty unique identifier for this extractor."""
        ...

    @property
    def extractor_version(self) -> str:
        """Non-empty semantic or build version for this extractor."""
        ...

    @property
    def entity_type(self) -> EntityType:
        """Canonical EntityType handled by this extractor."""
        ...

    def extract_many(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> tuple[ExtractionResult, ...]:
        """Extract normalized entities from the raw extraction source.

        Args:
            source: Raw immutable extraction source evidence.
            extracted_at: Timezone-aware timestamp provided by the caller.

        Returns:
            A tuple of immutable ExtractionResult instances.
        """
        ...


class BaseBatchExtractor(ABC):
    """Reusable abstract base class for batch extractors.

    Subclasses must define extractor_id, extractor_version, entity_type,
    and implement extract_many(). BaseBatchExtractor does not parse HTML,
    does not guess content, and does not implement route extraction.
    """

    @property
    @abstractmethod
    def extractor_id(self) -> str:
        """Non-empty unique identifier for this extractor."""
        ...

    @property
    @abstractmethod
    def extractor_version(self) -> str:
        """Non-empty semantic or build version for this extractor."""
        ...

    @property
    @abstractmethod
    def entity_type(self) -> EntityType:
        """Canonical EntityType handled by this extractor."""
        ...

    def build_provenance(
        self,
        source: ExtractionSource,
        *,
        extracted_at: datetime,
        verification: VerificationState = VerificationState.AUTOMATIC,
    ) -> SourceProvenance:
        """Build a SourceProvenance record bound to this extractor's metadata."""
        return build_source_provenance(
            source=source,
            extracted_at=extracted_at,
            extractor_id=self.extractor_id,
            extractor_version=self.extractor_version,
            verification=verification,
        )

    @abstractmethod
    def extract_many(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> tuple[ExtractionResult, ...]:
        """Extract normalized entities from source. Must be implemented by subclass."""
        ...

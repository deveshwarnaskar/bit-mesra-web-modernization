"""Structured exception classes for the extractor framework (CRAWL-018)."""

from __future__ import annotations


class ExtractionFrameworkError(Exception):
    """Base exception for all extractor framework errors."""


class InvalidExtractorError(ExtractionFrameworkError):
    """Raised when an extractor does not conform to protocol or has invalid metadata."""


class DuplicateExtractorError(ExtractionFrameworkError):
    """Raised when an extractor is registered with an ID that already exists."""


class ExtractorNotFoundError(ExtractionFrameworkError):
    """Raised when an extractor cannot be found by ID in the registry."""


class ExtractionContractError(ExtractionFrameworkError):
    """Raised when extraction output violates contract invariants or provenance."""


class GenericPageExtractionError(ExtractionFrameworkError):
    """Raised when a GenericPage snapshot cannot be extracted safely."""


class DepartmentExtractionError(ExtractionFrameworkError):
    """Raised when a Department snapshot cannot be extracted safely."""


class ProfileExtractionError(ExtractionFrameworkError):
    """Raised when a Person profile snapshot cannot be extracted safely."""


class NoticeExtractionError(ExtractionFrameworkError):
    """Raised when a Notice current-updates snapshot cannot be extracted safely."""


class ProgramExtractionError(ExtractionFrameworkError):
    """Raised when a Program snapshot cannot be extracted safely."""


class EventExtractionError(ExtractionFrameworkError):
    """Raised when an Event listing snapshot cannot be extracted safely."""


class NewsExtractionError(ExtractionFrameworkError):
    """Raised when a News detail snapshot cannot be extracted safely."""


class AchievementExtractionError(ExtractionFrameworkError):
    """Raised when an Achievement detail snapshot cannot be extracted safely."""


class PublicationExtractionError(ExtractionFrameworkError):
    """Raised when a Publication listing snapshot cannot be extracted safely."""


class DocumentWrapperExtractionError(ExtractionFrameworkError):
    """Raised when a document wrapper snapshot cannot be extracted safely."""

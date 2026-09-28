"""Error hierarchy for the normalized snapshot exporter (CRAWL-025)."""

from __future__ import annotations


class NormalizedExportError(Exception):
    """Base error for normalized snapshot export failures."""


class EvidenceInvariantError(NormalizedExportError):
    """Fatal invariant failure regarding source crawl evidence or store integrity."""


class DuplicateEntityIdError(NormalizedExportError):
    """Fatal invariant failure when an entity ID is duplicated across the snapshot."""


class ConfigurationError(NormalizedExportError):
    """Exporter configuration or input argument validation error."""


class OutputPublicationError(NormalizedExportError):
    """Failure during atomic publication of export output files."""

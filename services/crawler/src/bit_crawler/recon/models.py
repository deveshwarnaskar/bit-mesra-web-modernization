"""Immutable typed models and explicit errors for offline recon seed import (CRAWL-006).

The importer bridges saved reconnaissance evidence and the CRAWL-003 URL
registry. These models carry the deterministic summary of one import pass plus
the explicit error hierarchy for evidence problems. Malformed individual URLs
are never whole-import errors: they become :class:`ReconImportIssue` values on
the result. Missing files and structurally invalid CSV are fatal and raise the
corresponding :class:`ReconImportError` subclass.
"""

from __future__ import annotations

from dataclasses import dataclass

REQUIRED_EVIDENCE_FILES: tuple[str, ...] = (
    "sitemap.xml",
    "list_mode_export.csv",
    "internal_all.csv",
    "external_all.csv",
    "all_outlinks.csv",
)


class ReconImportError(Exception):
    """Base error for offline reconnaissance seed import (CRAWL-006)."""


class ReconEvidenceMissingError(ReconImportError):
    """The evidence directory or a required evidence file is missing/unreadable."""


class ReconEvidenceFormatError(ReconImportError):
    """A required evidence input failed structural validation (CSV/XML/headers)."""


@dataclass(frozen=True)
class ReconImportIssue:
    """One non-fatal review item for evidence that must not be guessed.

    ``raw_url`` is the exact source text, ``warnings`` is a deterministic tuple
    of machine-readable codes, and ``suggested_repair`` is informational only:
    the importer never applies it. ``source_ref`` pinpoints the evidence
    location (``sitemap.xml:record:N`` or ``all_outlinks.csv:row:N``).
    """

    source_file: str
    source_ref: str
    raw_url: str
    warnings: tuple[str, ...]
    suggested_repair: str | None = None


@dataclass(frozen=True)
class ReconImportResult:
    """Deterministic aggregate summary of one offline recon seed import.

    ``review_issues`` is ordered by source encounter order: sitemap records
    first (in document order), then unique outlink destinations (in
    first-occurrence row order).
    """

    sitemap_records_seen: int
    sitemap_observations_imported: int
    outlink_rows_seen: int
    outlink_unique_raw_destinations: int
    outlink_observations_imported: int
    unique_normalized_identities_touched: int
    review_issues: tuple[ReconImportIssue, ...]


__all__ = [
    "REQUIRED_EVIDENCE_FILES",
    "ReconEvidenceFormatError",
    "ReconEvidenceMissingError",
    "ReconImportError",
    "ReconImportIssue",
    "ReconImportResult",
]

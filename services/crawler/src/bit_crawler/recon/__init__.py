"""Offline, deterministic reconnaissance seed import (CRAWL-006).

CRAWL-006 bridges the locked caller-supplied reconnaissance evidence folder and
the CRAWL-003 URL registry. It makes no network requests, adds no dependencies,
and adds no migrations. Seeds come from ``sitemap.xml`` and ``all_outlinks.csv``
via the existing sitemap parser, URL normalizer, and registry repository.
"""

from __future__ import annotations

from bit_crawler.recon.importer import import_recon_seeds
from bit_crawler.recon.models import (
    REQUIRED_EVIDENCE_FILES,
    ReconEvidenceFormatError,
    ReconEvidenceMissingError,
    ReconImportError,
    ReconImportIssue,
    ReconImportResult,
)

__all__ = [
    "REQUIRED_EVIDENCE_FILES",
    "ReconEvidenceFormatError",
    "ReconEvidenceMissingError",
    "ReconImportError",
    "ReconImportIssue",
    "ReconImportResult",
    "import_recon_seeds",
]

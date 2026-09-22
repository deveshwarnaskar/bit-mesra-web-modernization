"""Deterministic offline reconnaissance seed importer (CRAWL-006).

This module bridges the locked, caller-supplied reconnaissance evidence folder
and the CRAWL-003 URL registry. It is fully offline: it makes exactly zero
network requests and uses only the Python standard library plus existing
``bit_crawler`` modules (``bit_crawler.sitemap.parse_sitemap``,
``bit_crawler.normalization.normalize_url``, and
``bit_crawler.registry.RegistryRepository``), which it never reimplements.

Evidence contract
-----------------
The caller supplies ``evidence_dir`` containing exactly five required files
(``sitemap.xml``, ``list_mode_export.csv``, ``internal_all.csv``,
``external_all.csv``, ``all_outlinks.csv``). CRAWL-006 seeds come from two of
them: ``sitemap.xml`` and ``all_outlinks.csv``. The other three files are
validated as present and readable but are not parsed by this ticket. Evidence
files are only ever opened for reading; they are never modified.

CSV line numbering
------------------
``all_outlinks.csv`` is read with :func:`csv.DictReader` opened as
``utf-8-sig`` (BOM-safe) with ``newline=""`` (newline-safe). The header row is
line 1, so the first data row is line 2. ``source_ref`` values use the physical
source line reported by the reader, e.g. ``all_outlinks.csv:row:2``.

Determinism
-----------
All source order is preserved: sitemap records in document order (each with a
distinct ``sitemap.xml:record:<index>`` reference), and outlink rows in file
order deduplicated to one seed observation per *exact raw* destination string
using the earliest row's line number. No system local time is used; every
``seen_at`` / ``discovered_at`` comes from the caller's ``observed_at``.

Idempotency
-----------
Re-running the import with the same evidence, ``observed_at``, and
``crawl_run_id`` creates no duplicate discovery events: the registry's
deterministic discovery identity already covers ``url_id``, ``crawl_run_id``,
``source_type``, ``source_ref``, ``parent_url_id``, and
``discovered_raw_url``.

Safety
------
Conservative behaviour is inherited from CRAWL-004: any URL whose
normalization reports ``review_required`` or no ``normalized_url`` is never
registered and never guessed. A mechanically obvious repair lives only in
``suggested_repair`` on a review issue. A malformed ``lastmod`` alone never
blocks a valid sitemap ``loc`` from becoming a seed; the metadata warning is
reported separately and the ``lastmod`` is never rewritten.
"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from bit_crawler.normalization import UrlNormalizationResult, normalize_url
from bit_crawler.recon.models import (
    REQUIRED_EVIDENCE_FILES,
    ReconEvidenceFormatError,
    ReconEvidenceMissingError,
    ReconImportError,
    ReconImportIssue,
    ReconImportResult,
)
from bit_crawler.registry import (
    CrawlState,
    DiscoverySourceType,
    RegistryRepository,
    UrlClassification,
)
from bit_crawler.sitemap import SitemapDocumentType, parse_sitemap
from bit_crawler.sitemap.models import SitemapIndexRecord, SitemapUrlRecord

SITEMAP_FILE = "sitemap.xml"
ALL_OUTLINKS_FILE = "all_outlinks.csv"
REQUIRED_CSV_COLUMNS = ("Source", "Destination")


def _require_aware_observed_at(observed_at: datetime) -> None:
    if observed_at.tzinfo is None or observed_at.utcoffset() is None:
        raise ReconImportError(
            "observed_at must be timezone-aware; naive datetimes are rejected"
        )


def _validate_evidence_dir(evidence_dir: Path) -> None:
    if not evidence_dir.exists() or not evidence_dir.is_dir():
        raise ReconEvidenceMissingError(
            f"evidence directory not found or not a directory: {evidence_dir}"
        )
    for name in REQUIRED_EVIDENCE_FILES:
        path = evidence_dir / name
        if not path.is_file():
            raise ReconEvidenceMissingError(f"required evidence file missing: {name}")


def _validate_readable(path: Path) -> None:
    try:
        with path.open("rb"):
            pass
    except OSError as exc:
        raise ReconEvidenceMissingError(
            f"required evidence file is not readable: {path.name}"
        ) from exc


def _validate_outlink_headers(path: Path) -> None:
    """Require the ``Source`` and ``Destination`` columns before any DB write."""
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fields: list[str] = list(reader.fieldnames or [])
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise ReconEvidenceFormatError(
            f"all_outlinks.csv is not readable as CSV: {exc}"
        ) from exc
    missing = [column for column in REQUIRED_CSV_COLUMNS if column not in fields]
    if missing:
        raise ReconEvidenceFormatError(
            "all_outlinks.csv is missing required column(s): " + ", ".join(missing)
        )


def _load_sitemap_bytes(evidence_dir: Path) -> bytes:
    _validate_readable(evidence_dir / SITEMAP_FILE)
    try:
        return (evidence_dir / SITEMAP_FILE).read_bytes()
    except OSError as exc:
        raise ReconEvidenceMissingError(
            f"required evidence file is not readable: {SITEMAP_FILE}"
        ) from exc


def _merged_warnings(
    normalization: UrlNormalizationResult, record_warnings: tuple[str, ...]
) -> tuple[str, ...]:
    """Deterministically merge normalization warnings and record metadata warnings.

    Normalization warnings come first; any record warning (for example
    ``missing_loc`` or ``invalid_lastmod``) not already present is appended.
    """
    combined = list(normalization.warnings)
    for warning in record_warnings:
        if warning not in combined:
            combined.append(warning)
    return tuple(combined)


def _import_sitemap_records(
    repository: RegistryRepository,
    records: tuple[SitemapUrlRecord | SitemapIndexRecord, ...],
    *,
    observed_at: datetime,
    crawl_run_id: int | None,
    issues: list[ReconImportIssue],
    identities: set[str],
) -> tuple[int, int]:
    """Register safe sitemap records and emit review issues for the rest.

    Returns ``(records_seen, observations_imported)``. A safe record
    (``normalized_url`` present and not review-required) is registered with
    ``official_sitemap`` provenance even when it carries metadata warnings such
    as ``invalid_lastmod``; those warnings are reported separately and never
    rewrite the raw lastmod. Sitemap duplicate records each keep their distinct
    ``source_ref`` and remain distinct observations.
    """
    seen = 0
    imported = 0
    for record in records:
        seen += 1
        source_ref = f"{SITEMAP_FILE}:record:{record.record_index}"
        normalization = record.normalization
        raw_loc = record.raw_loc
        if (
            normalization.normalized_url is not None
            and not normalization.review_required
        ):
            url = repository.register_url(
                raw_loc,
                normalization.normalized_url,
                classification=UrlClassification.UNKNOWN,
                crawl_state=CrawlState.PENDING,
                seen_at=observed_at,
            )
            repository.record_discovery(
                url.id,
                DiscoverySourceType.OFFICIAL_SITEMAP,
                raw_loc,
                crawl_run_id=crawl_run_id,
                source_ref=source_ref,
                discovered_at=observed_at,
            )
            imported += 1
            identities.add(url.normalized_url)
            if record.warnings:
                issues.append(
                    ReconImportIssue(
                        source_file=SITEMAP_FILE,
                        source_ref=source_ref,
                        raw_url=raw_loc,
                        warnings=record.warnings,
                    )
                )
        else:
            issues.append(
                ReconImportIssue(
                    source_file=SITEMAP_FILE,
                    source_ref=source_ref,
                    raw_url=raw_loc,
                    warnings=_merged_warnings(normalization, record.warnings),
                    suggested_repair=normalization.suggested_repair,
                )
            )
    return seen, imported


def _import_outlinks(
    repository: RegistryRepository,
    path: Path,
    *,
    observed_at: datetime,
    crawl_run_id: int | None,
    issues: list[ReconImportIssue],
    identities: set[str],
) -> tuple[int, int, int]:
    """Import unique exact raw outlink destinations as seeds.

    Returns ``(rows_seen, unique_raw_destinations, observations_imported)``.
    Rows are deduplicated by the exact ``Destination`` cell text, preserving
    first-occurrence source order and using the first row's physical CSV line
    number as the deterministic ``source_ref``. The raw text is never lowercased
    or trimmed before it is preserved; ``normalize_url`` runs only after the raw
    value has been captured, and its result is the identity key.
    """
    first_occurrence: dict[str, int] = {}
    rows_seen = 0
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                rows_seen += 1
                raw = row.get("Destination")
                if raw is None:
                    raw = ""
                if raw not in first_occurrence:
                    first_occurrence[raw] = reader.line_num
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ReconEvidenceFormatError(f"all_outlinks.csv is malformed: {exc}") from exc

    imported = 0
    for raw, line in first_occurrence.items():
        source_ref = f"{ALL_OUTLINKS_FILE}:row:{line}"
        normalization = normalize_url(raw)
        if (
            normalization.normalized_url is not None
            and not normalization.review_required
        ):
            url = repository.register_url(
                raw,
                normalization.normalized_url,
                classification=UrlClassification.UNKNOWN,
                crawl_state=CrawlState.PENDING,
                seen_at=observed_at,
            )
            repository.record_discovery(
                url.id,
                DiscoverySourceType.RECON_OUTLINK_EXPORT,
                raw,
                crawl_run_id=crawl_run_id,
                source_ref=source_ref,
                discovered_at=observed_at,
            )
            imported += 1
            identities.add(url.normalized_url)
        else:
            issues.append(
                ReconImportIssue(
                    source_file=ALL_OUTLINKS_FILE,
                    source_ref=source_ref,
                    raw_url=raw,
                    warnings=normalization.warnings,
                    suggested_repair=normalization.suggested_repair,
                )
            )
    return rows_seen, len(first_occurrence), imported


def import_recon_seeds(
    evidence_dir: Path,
    repository: RegistryRepository,
    *,
    observed_at: datetime,
    crawl_run_id: int | None = None,
) -> ReconImportResult:
    """Import reconnaissance seeds from a caller-supplied evidence folder.

    The importer is deterministic and fully offline. All basic evidence and
    header validation completes before any database write begins. Missing
    evidence or malformed CSV structure fail fast with explicit
    :class:`ReconImportError` subclasses; malformed individual URLs become
    review issues on the returned :class:`ReconImportResult`.
    """
    _require_aware_observed_at(observed_at)
    _validate_evidence_dir(evidence_dir)
    _validate_readable(evidence_dir / ALL_OUTLINKS_FILE)
    _validate_outlink_headers(evidence_dir / ALL_OUTLINKS_FILE)

    issues: list[ReconImportIssue] = []
    identities: set[str] = set()

    sitemap_bytes = _load_sitemap_bytes(evidence_dir)
    parsed = parse_sitemap(sitemap_bytes)
    if parsed.document_type is SitemapDocumentType.URLSET:
        sitemap_seen, sitemap_imported = _import_sitemap_records(
            repository,
            parsed.url_records,
            observed_at=observed_at,
            crawl_run_id=crawl_run_id,
            issues=issues,
            identities=identities,
        )
    elif parsed.document_type is SitemapDocumentType.SITEMAPINDEX:
        # Child sitemap locs are registered as discovered identities with
        # official_sitemap provenance. Child files are NEVER fetched or parsed.
        sitemap_seen, sitemap_imported = _import_sitemap_records(
            repository,
            parsed.index_records,
            observed_at=observed_at,
            crawl_run_id=crawl_run_id,
            issues=issues,
            identities=identities,
        )
    else:
        raise ReconEvidenceFormatError(
            "sitemap.xml is not a supported sitemap document "
            f"(document warnings: {parsed.document_warnings})"
        )

    outlink_file = evidence_dir / ALL_OUTLINKS_FILE
    outlink_rows, outlink_pages, outlink_imported = _import_outlinks(
        repository,
        outlink_file,
        observed_at=observed_at,
        crawl_run_id=crawl_run_id,
        issues=issues,
        identities=identities,
    )

    return ReconImportResult(
        sitemap_records_seen=sitemap_seen,
        sitemap_observations_imported=sitemap_imported,
        outlink_rows_seen=outlink_rows,
        outlink_unique_raw_destinations=outlink_pages,
        outlink_observations_imported=outlink_imported,
        unique_normalized_identities_touched=len(identities),
        review_issues=tuple(issues),
    )


__all__ = ["import_recon_seeds"]

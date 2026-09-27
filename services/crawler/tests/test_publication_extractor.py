"""Tests for PublicationListingExtractor (CRAWL-024)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bit_crawler.extractors import (
    BaseBatchExtractor,
    BatchExtractorRegistry,
    EntityType,
    ExtractionConfidence,
    ExtractionReviewState,
    ExtractionSource,
    PublicationExtractionError,
    PublicationListingExtractor,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "extractors" / "crawl024"
PUB_FIXTURE_PATH = (
    FIXTURES_DIR
    / "07fdd598a8f0a619852382607e452b3a91fb9d28365b30be9d07e0df72b9db6b.html"
)
PUB_EXPECTED_SHA = "07fdd598a8f0a619852382607e452b3a91fb9d28365b30be9d07e0df72b9db6b"
PUB_URL = "https://bitmesra.ac.in/publication/Details/1/51"


def test_publication_fixture_sha_integrity() -> None:
    raw_bytes = PUB_FIXTURE_PATH.read_bytes()
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    assert actual_sha == PUB_EXPECTED_SHA


def test_publication_listing_extractor_real_fixture() -> None:
    raw_html = PUB_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=PUB_URL,
        source_snapshot_id="snap-pub-001",
        source_sha256=PUB_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="publication",
    )
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)
    extractor = PublicationListingExtractor()

    assert isinstance(extractor, BaseBatchExtractor)
    assert extractor.extractor_id == "publication"
    assert extractor.extractor_version == "1.0.0"
    assert extractor.entity_type == EntityType.PUBLICATION
    assert EntityType.PUBLICATION.value == "publication"

    results = extractor.extract_many(source, extracted_at=extracted_at)

    # 1. EXACT 113 results
    assert len(results) == 113

    # 2. Unique IDs for all 113 even if citation text duplicates
    ids = [r.entity["id"] for r in results]
    assert len(set(ids)) == 113

    # 3. Category distribution exactly 38 / 27 / 48
    other_cats = [
        r for r in results if r.entity.get("categoryLabel") == "Other Journals"
    ]
    scopus_cats = [
        r
        for r in results
        if r.entity.get("categoryLabel") == "Non-paid Scopus Journals"
    ]
    sci_cats = [
        r for r in results if r.entity.get("categoryLabel") == "SCI/SSCI Journals"
    ]

    assert len(other_cats) == 38
    assert len(scopus_cats) == 27
    assert len(sci_cats) == 48

    # 4. First record assertion
    first_ent = results[0].entity
    assert first_ent["categoryLabel"] == "Other Journals"
    assert first_ent["authorsText"] == "Anjana Dwivedi, Paulami Ganguly"
    assert first_ent["title"].startswith(
        "Anjana Dwivedi, Paulami Ganguly ;Comparison of the effect"
    )
    # First record with absent year does not invent yearLabel
    assert "yearLabel" not in first_ent

    # 5. Select one late source record with visible final <b> year
    # Second record in Scopus category has <b>2002</b>
    scopus_rec2 = scopus_cats[1].entity
    assert scopus_rec2["authorsText"] == "Sinha, R. K."
    assert scopus_rec2["yearLabel"] == "2002"

    # 6. Last record remains present, proving no truncation
    last_ent = results[-1].entity
    assert last_ent["categoryLabel"] == "SCI/SSCI Journals"

    # Provenance exact for all
    for r in results:
        assert r.confidence == ExtractionConfidence.HIGH
        assert r.review_state == ExtractionReviewState.ACCEPTED
        prov = r.entity["provenance"][0]
        assert prov["sourceUrl"] == PUB_URL
        assert prov["sourceSnapshotId"] == "snap-pub-001"
        assert prov["sourceSha256"] == PUB_EXPECTED_SHA
        assert prov["extractorId"] == "publication"


def test_publication_sha_mismatch_fails() -> None:
    raw_html = PUB_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=PUB_URL,
        source_snapshot_id="snap-pub-001",
        source_sha256="0000000000000000000000000000000000000000000000000000000000000000",
        raw_html=raw_html,
        route_family="publication",
    )
    extractor = PublicationListingExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(PublicationExtractionError, match="Source SHA-256 mismatch"):
        extractor.extract_many(source, extracted_at=extracted_at)


def test_publication_case_sensitive_route_fails() -> None:
    raw_html = PUB_FIXTURE_PATH.read_bytes()

    # lowercase details instead of Details
    source = ExtractionSource(
        source_url="https://bitmesra.ac.in/publication/details/1/51",
        source_snapshot_id="snap-pub-001",
        source_sha256=PUB_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="publication",
    )
    extractor = PublicationListingExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(PublicationExtractionError, match="Path mismatch"):
        extractor.extract_many(source, extracted_at=extracted_at)


def test_publication_no_records_fails() -> None:
    raw_html = b"<html><body><div id='accordion'></div></body></html>"
    sha = hashlib.sha256(raw_html).hexdigest()
    source = ExtractionSource(
        source_url=PUB_URL,
        source_snapshot_id="snap-pub-001",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="publication",
    )
    extractor = PublicationListingExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(
        PublicationExtractionError, match="No meaningful publication records"
    ):
        extractor.extract_many(source, extracted_at=extracted_at)


def test_publication_synthetic_missing_category_label() -> None:
    raw_html = (
        b"<div id='accordion'><div class='card'>"
        b"<div class='card-body'><ul class='custombullet-list'>"
        b"<li><b>Author A</b>; Title of paper; <b>2025</b></li>"
        b"</ul></div></div></div>"
    )
    sha = hashlib.sha256(raw_html).hexdigest()
    source = ExtractionSource(
        source_url=PUB_URL,
        source_snapshot_id="snap-pub-001",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="publication",
    )
    extractor = PublicationListingExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    results = extractor.extract_many(source, extracted_at=extracted_at)
    assert len(results) == 1
    res = results[0]
    assert res.confidence == ExtractionConfidence.MEDIUM
    assert res.review_state == ExtractionReviewState.REVIEW_REQUIRED
    assert res.review_reasons == ("publication-category-missing",)
    assert res.entity["authorsText"] == "Author A"
    assert res.entity["yearLabel"] == "2025"


def test_publication_batch_registry_integration() -> None:
    registry = BatchExtractorRegistry()
    extractor = PublicationListingExtractor()
    registry.register(extractor)

    raw_html = PUB_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=PUB_URL,
        source_snapshot_id="snap-pub-001",
        source_sha256=PUB_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="publication",
    )
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    results = registry.extract_many("publication", source, extracted_at=extracted_at)
    assert len(results) == 113

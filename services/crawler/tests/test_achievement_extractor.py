"""Tests for AchievementExtractor (CRAWL-024)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bit_crawler.extractors import (
    AchievementExtractionError,
    AchievementExtractor,
    BaseExtractor,
    EntityType,
    ExtractionConfidence,
    ExtractionReviewState,
    ExtractionSource,
    ExtractorRegistry,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "extractors" / "crawl024"
ACHIEVEMENT_FIXTURE_PATH = (
    FIXTURES_DIR
    / "fcec049d93dd9bcc3012f9de1f5349da925e3672ec5998d13e220f966874392f.html"
)
ACHIEVEMENT_EXPECTED_SHA = (
    "fcec049d93dd9bcc3012f9de1f5349da925e3672ec5998d13e220f966874392f"
)
ACHIEVEMENT_URL = "https://bitmesra.ac.in/achievement/details/1/281"


def test_achievement_fixture_sha_integrity() -> None:
    raw_bytes = ACHIEVEMENT_FIXTURE_PATH.read_bytes()
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    assert actual_sha == ACHIEVEMENT_EXPECTED_SHA


def test_achievement_extractor_real_fixture() -> None:
    raw_html = ACHIEVEMENT_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=ACHIEVEMENT_URL,
        source_snapshot_id="snap-achieve-001",
        source_sha256=ACHIEVEMENT_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="achievement",
    )
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)
    extractor = AchievementExtractor()

    assert isinstance(extractor, BaseExtractor)
    assert extractor.extractor_id == "achievement"
    assert extractor.extractor_version == "1.0.0"
    assert extractor.entity_type == EntityType.ACHIEVEMENT
    assert EntityType.ACHIEVEMENT.value == "achievement"

    result = extractor.extract(source, extracted_at=extracted_at)
    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED
    assert result.review_reasons == ()

    entity = result.entity
    assert entity["entityType"] == "achievement"
    # Does not use generic document title "Achievement Details" as entity title
    assert entity["title"] == (
        "Innovation on EEG-based wheelchair navigation by the Researchers of BIT Mesra"
    )

    # bodyHtml preserves both wheelchair image paths
    body_html = entity["bodyHtml"]
    assert "/UploadedDocuments/pratyush_869/images/wheelchair.jpeg" in body_html
    assert "/UploadedDocuments/pratyush_869/images/wheelchair_tech.jpeg" in body_html

    # No invented sourceDateLabel
    assert "sourceDateLabel" not in entity

    # Provenance
    assert len(entity["provenance"]) == 1
    prov = entity["provenance"][0]
    assert prov["sourceUrl"] == ACHIEVEMENT_URL
    assert prov["sourceSnapshotId"] == "snap-achieve-001"
    assert prov["sourceSha256"] == ACHIEVEMENT_EXPECTED_SHA
    assert prov["extractorId"] == "achievement"
    assert prov["extractorVersion"] == "1.0.0"


def test_achievement_synthetic_title_only_missing_content() -> None:
    raw_html = (
        b"<html><body>"
        b"<h4 id='ContentPlaceHolder_Main_body_Main_Content_Body_Content_ctitle'>"
        b"Title Only Achievement</h4>"
        b"</body></html>"
    )
    sha = hashlib.sha256(raw_html).hexdigest()
    source = ExtractionSource(
        source_url=ACHIEVEMENT_URL,
        source_snapshot_id="snap-achieve-001",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="achievement",
    )
    extractor = AchievementExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    result = extractor.extract(source, extracted_at=extracted_at)
    assert result.confidence == ExtractionConfidence.MEDIUM
    assert result.review_state == ExtractionReviewState.REVIEW_REQUIRED
    assert result.review_reasons == ("achievement-content-selector-missing",)
    assert result.entity["title"] == "Title Only Achievement"


def test_achievement_missing_title_selector_fails() -> None:
    raw_html = b"<html><body><div>No title element</div></body></html>"
    sha = hashlib.sha256(raw_html).hexdigest()
    source = ExtractionSource(
        source_url=ACHIEVEMENT_URL,
        source_snapshot_id="snap-achieve-001",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="achievement",
    )
    extractor = AchievementExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(AchievementExtractionError, match="Title selector .* not found"):
        extractor.extract(source, extracted_at=extracted_at)


def test_achievement_sha_mismatch_fails() -> None:
    raw_html = ACHIEVEMENT_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=ACHIEVEMENT_URL,
        source_snapshot_id="snap-achieve-001",
        source_sha256="0000000000000000000000000000000000000000000000000000000000000000",
        raw_html=raw_html,
        route_family="achievement",
    )
    extractor = AchievementExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(AchievementExtractionError, match="Source SHA-256 mismatch"):
        extractor.extract(source, extracted_at=extracted_at)


def test_achievement_wrong_route_family_fails() -> None:
    raw_html = ACHIEVEMENT_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=ACHIEVEMENT_URL,
        source_snapshot_id="snap-achieve-001",
        source_sha256=ACHIEVEMENT_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="edudepartment/achievement",
    )
    extractor = AchievementExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(AchievementExtractionError, match="Route family mismatch"):
        extractor.extract(source, extracted_at=extracted_at)


def test_achievement_extractor_registry_integration() -> None:
    registry = ExtractorRegistry()
    extractor = AchievementExtractor()
    registry.register(extractor)

    raw_html = ACHIEVEMENT_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=ACHIEVEMENT_URL,
        source_snapshot_id="snap-achieve-001",
        source_sha256=ACHIEVEMENT_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="achievement",
    )
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    res = registry.extract("achievement", source, extracted_at=extracted_at)
    assert res.entity["title"] == (
        "Innovation on EEG-based wheelchair navigation by the Researchers of BIT Mesra"
    )

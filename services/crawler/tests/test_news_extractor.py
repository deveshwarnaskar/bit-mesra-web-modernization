"""Tests for NewsExtractor (CRAWL-024)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bit_crawler.extractors import (
    BaseExtractor,
    EntityType,
    ExtractionConfidence,
    ExtractionReviewState,
    ExtractionSource,
    ExtractorRegistry,
    NewsExtractionError,
    NewsExtractor,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "extractors" / "crawl024"
NEWS_FIXTURE_PATH = (
    FIXTURES_DIR
    / "7233a790d4b8fbc2401181b144f84e098a1d1269b31b9d9c0fccdd1a35dca369.html"
)
NEWS_EXPECTED_SHA = "7233a790d4b8fbc2401181b144f84e098a1d1269b31b9d9c0fccdd1a35dca369"
NEWS_URL = "https://bitmesra.ac.in/Show_edu_news/1/335/169"


def test_news_fixture_sha_integrity() -> None:
    raw_bytes = NEWS_FIXTURE_PATH.read_bytes()
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    assert actual_sha == NEWS_EXPECTED_SHA


def test_news_extractor_real_fixture() -> None:
    raw_html = NEWS_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=NEWS_URL,
        source_snapshot_id="snap-news-001",
        source_sha256=NEWS_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="Show_edu_news",
    )
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)
    extractor = NewsExtractor()

    assert isinstance(extractor, BaseExtractor)
    assert extractor.extractor_id == "news"
    assert extractor.extractor_version == "1.0.0"
    assert extractor.entity_type == EntityType.NEWS

    result = extractor.extract(source, extracted_at=extracted_at)
    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED
    assert result.review_reasons == ()

    entity = result.entity
    assert entity["entityType"] == "news"
    assert entity["title"] == "Admission to 5 Years Integrated M.Sc. Programme 2025"

    # Body preserves PDF link text and URL
    body_html = entity["bodyHtml"]
    assert "Poster_IMSc_Final" in body_html
    assert "5 Years Integrated" in body_html
    assert "Physics" in body_html
    assert "Programme" in body_html
    assert "2025" in body_html
    assert "(click here)" in body_html

    # Global/sidebar achievement titles NOT in bodyHtml/sourceLinks
    assert "Innovation on EEG-based wheelchair navigation" not in body_html
    for link in entity["sourceLinks"]:
        assert "wheelchair" not in link["url"]

    # publishedAt/sourceDateLabel absent
    assert "publishedAt" not in entity
    assert "sourceDateLabel" not in entity

    # Provenance
    assert len(entity["provenance"]) == 1
    prov = entity["provenance"][0]
    assert prov["sourceUrl"] == NEWS_URL
    assert prov["sourceSnapshotId"] == "snap-news-001"
    assert prov["sourceSha256"] == NEWS_EXPECTED_SHA
    assert prov["extractorId"] == "news"
    assert prov["extractorVersion"] == "1.0.0"


def test_news_sha_mismatch_fails() -> None:
    raw_html = NEWS_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=NEWS_URL,
        source_snapshot_id="snap-news-001",
        source_sha256="0000000000000000000000000000000000000000000000000000000000000000",
        raw_html=raw_html,
        route_family="Show_edu_news",
    )
    extractor = NewsExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(NewsExtractionError, match="Source SHA-256 mismatch"):
        extractor.extract(source, extracted_at=extracted_at)


def test_news_wrong_route_family_fails() -> None:
    raw_html = NEWS_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=NEWS_URL,
        source_snapshot_id="snap-news-001",
        source_sha256=NEWS_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="BIT_News",
    )
    extractor = NewsExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(NewsExtractionError, match="Route family mismatch"):
        extractor.extract(source, extracted_at=extracted_at)


def test_news_wrong_path_fails() -> None:
    raw_html = NEWS_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url="https://bitmesra.ac.in/Show_edu_news/invalid",
        source_snapshot_id="snap-news-001",
        source_sha256=NEWS_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="Show_edu_news",
    )
    extractor = NewsExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(NewsExtractionError, match="Path mismatch"):
        extractor.extract(source, extracted_at=extracted_at)


def test_news_missing_title_selector_fails() -> None:
    raw_html = (
        b"<html><body>"
        b"<div id='ContentPlaceHolder_MainBody_Edu_lblPublishedContent'>"
        b"Body content</div></body></html>"
    )
    sha = hashlib.sha256(raw_html).hexdigest()
    source = ExtractionSource(
        source_url=NEWS_URL,
        source_snapshot_id="snap-news-001",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="Show_edu_news",
    )
    extractor = NewsExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(NewsExtractionError, match="Title selector .* not found"):
        extractor.extract(source, extracted_at=extracted_at)


def test_news_missing_body_selector_fails() -> None:
    raw_html = (
        b"<html><body>"
        b"<h4 id='ContentPlaceHolder_MainBody_Edu_ctitle'>Title</h4>"
        b"</body></html>"
    )
    sha = hashlib.sha256(raw_html).hexdigest()
    source = ExtractionSource(
        source_url=NEWS_URL,
        source_snapshot_id="snap-news-001",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="Show_edu_news",
    )
    extractor = NewsExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(NewsExtractionError, match="Body selector .* not found"):
        extractor.extract(source, extracted_at=extracted_at)


def test_news_extractor_registry_integration() -> None:
    registry = ExtractorRegistry()
    extractor = NewsExtractor()
    registry.register(extractor)

    raw_html = NEWS_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=NEWS_URL,
        source_snapshot_id="snap-news-001",
        source_sha256=NEWS_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="Show_edu_news",
    )
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    res = registry.extract("news", source, extracted_at=extracted_at)
    assert res.entity["title"] == "Admission to 5 Years Integrated M.Sc. Programme 2025"

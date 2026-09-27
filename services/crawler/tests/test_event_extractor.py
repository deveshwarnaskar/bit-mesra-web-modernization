"""Tests for EventListingExtractor (CRAWL-024)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bit_crawler.extractors import (
    BaseBatchExtractor,
    BatchExtractorRegistry,
    EntityType,
    EventExtractionError,
    EventListingExtractor,
    ExtractionConfidence,
    ExtractionReviewState,
    ExtractionSource,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "extractors" / "crawl024"
EVENT_FIXTURE_PATH = (
    FIXTURES_DIR
    / "a613af88368f5a58a06682b347f6b281c6da6c3d20fb1ce27b9500d282b3aaef.html"
)
EVENT_EXPECTED_SHA = "a613af88368f5a58a06682b347f6b281c6da6c3d20fb1ce27b9500d282b3aaef"
EVENT_URL = "https://bitmesra.ac.in/Show_Events/1/500"


def test_event_fixture_sha_integrity() -> None:
    raw_bytes = EVENT_FIXTURE_PATH.read_bytes()
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    assert actual_sha == EVENT_EXPECTED_SHA


def test_event_listing_extractor_real_fixture() -> None:
    raw_html = EVENT_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=EVENT_URL,
        source_snapshot_id="snap-event-001",
        source_sha256=EVENT_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="Show_Events",
    )
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)
    extractor = EventListingExtractor()

    assert isinstance(extractor, BaseBatchExtractor)
    assert extractor.extractor_id == "event"
    assert extractor.extractor_version == "1.0.0"
    assert extractor.entity_type == EntityType.EVENT

    results = extractor.extract_many(source, extracted_at=extracted_at)

    # 1. Exact batch size 2
    assert len(results) == 2

    # 2. Both retained, distinct IDs
    ids = [r.entity["id"] for r in results]
    assert len(set(ids)) == 2

    for res in results:
        assert res.confidence == ExtractionConfidence.HIGH
        assert res.review_state == ExtractionReviewState.ACCEPTED
        assert res.review_reasons == ()

        entity = res.entity
        assert entity["entityType"] == "event"
        assert entity["status"] == "current"
        assert list(entity["tags"]) == []
        assert list(entity["audienceIds"]) == []

        # startsAt/endsAt/location/locationLabel absent
        assert "startsAt" not in entity
        assert "endsAt" not in entity
        assert "location" not in entity
        assert "locationLabel" not in entity

        # bodyHtml contains evidence
        body_html = entity["bodyHtml"]
        assert "10-Jul-2025" in body_html
        assert "12-Jul-2025" in body_html
        assert "Centre for Food Engineering and Technology" in body_html

        # Provenance
        assert len(entity["provenance"]) == 1
        prov = entity["provenance"][0]
        assert prov["sourceUrl"] == EVENT_URL
        assert prov["sourceSnapshotId"] == "snap-event-001"
        assert prov["sourceSha256"] == EVENT_EXPECTED_SHA
        assert prov["extractorId"] == "event"
        assert prov["extractorVersion"] == "1.0.0"

    # Detail hrefs check
    item1_links = results[0].entity["sourceLinks"]
    urls1 = [link["url"] for link in item1_links]
    assert "https://bitmesra.ac.in/show/event_details/1/396" in urls1
    assert "https://bitmesra.ac.in/edudepartment/1/500" in urls1

    item2_links = results[1].entity["sourceLinks"]
    urls2 = [link["url"] for link in item2_links]
    assert "https://bitmesra.ac.in/show/event_details/1/395" in urls2


def test_event_sha_mismatch_fails_closed() -> None:
    raw_html = EVENT_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=EVENT_URL,
        source_snapshot_id="snap-event-001",
        source_sha256="0000000000000000000000000000000000000000000000000000000000000000",
        raw_html=raw_html,
        route_family="Show_Events",
    )
    extractor = EventListingExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(EventExtractionError, match="Source SHA-256 mismatch"):
        extractor.extract_many(source, extracted_at=extracted_at)


def test_event_wrong_route_family_fails() -> None:
    raw_html = EVENT_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=EVENT_URL,
        source_snapshot_id="snap-event-001",
        source_sha256=EVENT_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="BIT_Events",
    )
    extractor = EventListingExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(EventExtractionError, match="Route family mismatch"):
        extractor.extract_many(source, extracted_at=extracted_at)


def test_event_wrong_path_pattern_fails() -> None:
    raw_html = EVENT_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url="https://bitmesra.ac.in/Show_Events/invalid",
        source_snapshot_id="snap-event-001",
        source_sha256=EVENT_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="Show_Events",
    )
    extractor = EventListingExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(EventExtractionError, match="Path mismatch"):
        extractor.extract_many(source, extracted_at=extracted_at)


def test_event_no_candidate_rows_fails() -> None:
    raw_html = b"<html><body><div class='other'>No events</div></body></html>"
    sha = hashlib.sha256(raw_html).hexdigest()
    source = ExtractionSource(
        source_url=EVENT_URL,
        source_snapshot_id="snap-event-001",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="Show_Events",
    )
    extractor = EventListingExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    with pytest.raises(EventExtractionError, match="No candidate event listing rows"):
        extractor.extract_many(source, extracted_at=extracted_at)


def test_event_synthetic_missing_target_and_date_review_reasons() -> None:
    raw_html = (
        b"<div class='rs-latest-news'><div class='tab-content'>"
        b"<div class='news-list-item'><div class='news-title'>"
        b"<a>Event Without Target or Date</a></div></div>"
        b"</div></div>"
    )
    sha = hashlib.sha256(raw_html).hexdigest()
    source = ExtractionSource(
        source_url=EVENT_URL,
        source_snapshot_id="snap-event-001",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="Show_Events",
    )
    extractor = EventListingExtractor()
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    results = extractor.extract_many(source, extracted_at=extracted_at)
    assert len(results) == 1
    res = results[0]
    assert res.confidence == ExtractionConfidence.MEDIUM
    assert res.review_state == ExtractionReviewState.REVIEW_REQUIRED
    assert "event-detail-target-missing" in res.review_reasons
    assert "event-date-label-missing" in res.review_reasons


def test_event_batch_registry_integration() -> None:
    registry = BatchExtractorRegistry()
    extractor = EventListingExtractor()
    registry.register(extractor)

    raw_html = EVENT_FIXTURE_PATH.read_bytes()
    source = ExtractionSource(
        source_url=EVENT_URL,
        source_snapshot_id="snap-event-001",
        source_sha256=EVENT_EXPECTED_SHA,
        raw_html=raw_html,
        route_family="Show_Events",
    )
    extracted_at = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)

    results = registry.extract_many("event", source, extracted_at=extracted_at)
    assert len(results) == 2

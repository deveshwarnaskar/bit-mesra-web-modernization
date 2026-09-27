"""Deterministic EventListingExtractor for Gate-3 Show_Events routes (CRAWL-024)."""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

from bit_crawler.extractors._shared import (
    extract_node_source_links,
    normalize_text,
    sanitize_node,
    validate_route,
    verify_source_hash,
)
from bit_crawler.extractors.errors import EventExtractionError
from bit_crawler.extractors.models import (
    EntityType,
    ExtractionConfidence,
    ExtractionResult,
    ExtractionReviewState,
    ExtractionSource,
)
from bit_crawler.extractors.protocol import BaseBatchExtractor

_EVENT_ROUTE_FAMILY = "Show_Events"
_EVENT_PATH_PATTERN = r"^/Show_Events/[1-9][0-9]*/[1-9][0-9]*/?$"


class EventListingExtractor(BaseBatchExtractor):
    """Deterministic batch extractor for Event listing routes."""

    extractor_id: str = "event"
    extractor_version: str = "1.0.0"
    entity_type: EntityType = EntityType.EVENT

    def extract_many(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> tuple[ExtractionResult, ...]:
        verify_source_hash(source, EventExtractionError)
        validate_route(
            source,
            expected_family=_EVENT_ROUTE_FAMILY,
            path_pattern=_EVENT_PATH_PATTERN,
            error_cls=EventExtractionError,
        )

        soup = BeautifulSoup(source.raw_html, "lxml")
        candidate_rows = soup.select(".rs-latest-news .tab-content .news-list-item")
        if not candidate_rows:
            raise EventExtractionError("No candidate event listing rows found in page")

        provenance = self.build_provenance(source, extracted_at=extracted_at)
        results: list[ExtractionResult] = []

        for row_idx, row in enumerate(candidate_rows):
            a_tag = row.select_one(".news-title a")
            if not isinstance(a_tag, Tag):
                raise EventExtractionError(
                    f"Row {row_idx} missing .news-title a selector"
                )

            title = normalize_text(a_tag.get_text(" ", strip=True))
            if not title:
                raise EventExtractionError(f"Row {row_idx} title is empty")

            # Detail href
            raw_href = a_tag.get("href")
            detail_url: str | None = None
            if raw_href is not None and isinstance(raw_href, str) and raw_href.strip():
                detail_url = urljoin(source.source_url, raw_href.strip())

            # Visible date range
            date_tag = row.select_one(".news-date")
            date_label: str | None = None
            if isinstance(date_tag, Tag):
                date_text = normalize_text(date_tag.get_text(" ", strip=True))
                if date_text:
                    date_label = date_text

            # Sanitize row
            sanitized_row = sanitize_node(row)
            body_html = str(sanitized_row)
            source_links = extract_node_source_links(
                sanitized_row, source_url=source.source_url
            )

            # Quality metadata
            review_reasons: list[str] = []
            if detail_url is None:
                review_reasons.append("event-detail-target-missing")
            if date_label is None:
                review_reasons.append("event-date-label-missing")

            if not review_reasons:
                confidence = ExtractionConfidence.HIGH
                review_state = ExtractionReviewState.ACCEPTED
            else:
                confidence = ExtractionConfidence.MEDIUM
                review_state = ExtractionReviewState.REVIEW_REQUIRED

            # Stable identity preserving duplicates
            canonical_key = (
                f"{source.source_url}\0{row_idx}\0{detail_url or ''}\0{title}"
            )
            digest = hashlib.sha256(canonical_key.encode("utf-8")).hexdigest()
            event_id = f"event-{digest}"
            slug = f"event-{digest[:16]}"

            entity: dict[str, Any] = {
                "id": event_id,
                "slug": slug,
                "entityType": self.entity_type.value,
                "title": title,
                "bodyHtml": body_html,
                "contentSections": [{"bodyHtml": body_html, "order": 0}],
                "sourceLinks": source_links,
                "status": "current",
                "tags": [],
                "audienceIds": [],
                "provenance": [provenance.model_dump(mode="json", by_alias=True)],
            }

            result = ExtractionResult(
                entity_type=self.entity_type,
                entity=entity,
                confidence=confidence,
                review_state=review_state,
                review_reasons=tuple(review_reasons),
            )
            results.append(result)

        return tuple(results)

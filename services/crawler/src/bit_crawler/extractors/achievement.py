"""Deterministic AchievementExtractor for Gate-3 achievement routes (CRAWL-024)."""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any

from bs4 import BeautifulSoup, Tag

from bit_crawler.extractors._shared import (
    extract_node_source_links,
    normalize_text,
    sanitize_node,
    validate_route,
    verify_source_hash,
)
from bit_crawler.extractors.errors import AchievementExtractionError
from bit_crawler.extractors.models import (
    EntityType,
    ExtractionConfidence,
    ExtractionResult,
    ExtractionReviewState,
    ExtractionSource,
)
from bit_crawler.extractors.protocol import BaseExtractor

_ACHIEVEMENT_ROUTE_FAMILY = "achievement"
_ACHIEVEMENT_PATH_PATTERN = r"^/achievement/details/[1-9][0-9]*/[1-9][0-9]*/?$"

_TITLE_SELECTOR = "#ContentPlaceHolder_Main_body_Main_Content_Body_Content_ctitle"
_BODY_SELECTOR = (
    "#ContentPlaceHolder_Main_body_Main_Content_Body_Content_lblPublishedContent"
)


class AchievementExtractor(BaseExtractor):
    """Deterministic detail extractor for Achievement routes."""

    extractor_id: str = "achievement"
    extractor_version: str = "1.0.0"
    entity_type: EntityType = EntityType.ACHIEVEMENT

    def extract(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> ExtractionResult:
        verify_source_hash(source, AchievementExtractionError)
        validate_route(
            source,
            expected_family=_ACHIEVEMENT_ROUTE_FAMILY,
            path_pattern=_ACHIEVEMENT_PATH_PATTERN,
            error_cls=AchievementExtractionError,
        )

        soup = BeautifulSoup(source.raw_html, "lxml")

        title_node = soup.select_one(_TITLE_SELECTOR)
        if not isinstance(title_node, Tag):
            raise AchievementExtractionError(
                f"Title selector {_TITLE_SELECTOR!r} not found"
            )

        title = normalize_text(title_node.get_text(" ", strip=True))
        if not title:
            raise AchievementExtractionError("Achievement title is empty")

        body_node = soup.select_one(_BODY_SELECTOR)
        review_reasons: list[str] = []

        wrapper = soup.new_tag("div")
        wrapper.append(sanitize_node(title_node))

        if isinstance(body_node, Tag):
            sanitized_body = sanitize_node(body_node)
            wrapper.append(sanitized_body)

        body_html = str(wrapper)
        source_links = extract_node_source_links(wrapper, source_url=source.source_url)

        if body_node is None:
            review_reasons.append("achievement-content-selector-missing")
            confidence = ExtractionConfidence.MEDIUM
            review_state = ExtractionReviewState.REVIEW_REQUIRED
        else:
            confidence = ExtractionConfidence.HIGH
            review_state = ExtractionReviewState.ACCEPTED

        provenance = self.build_provenance(source, extracted_at=extracted_at)
        digest = hashlib.sha256(source.source_url.encode("utf-8")).hexdigest()
        achievement_id = f"achievement-{digest}"
        slug = f"achievement-{digest[:16]}"

        entity: dict[str, Any] = {
            "id": achievement_id,
            "slug": slug,
            "entityType": self.entity_type.value,
            "title": title,
            "bodyHtml": body_html,
            "contentSections": [{"bodyHtml": body_html, "order": 0, "heading": title}],
            "sourceLinks": source_links,
            "status": "current",
            "tags": [],
            "audienceIds": [],
            "provenance": [provenance.model_dump(mode="json", by_alias=True)],
        }

        return ExtractionResult(
            entity_type=self.entity_type,
            entity=entity,
            confidence=confidence,
            review_state=review_state,
            review_reasons=tuple(review_reasons),
        )

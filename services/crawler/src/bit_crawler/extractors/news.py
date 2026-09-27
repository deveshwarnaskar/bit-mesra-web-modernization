"""Deterministic NewsExtractor for Gate-3 Show_edu_news routes (CRAWL-024)."""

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
from bit_crawler.extractors.errors import NewsExtractionError
from bit_crawler.extractors.models import (
    EntityType,
    ExtractionConfidence,
    ExtractionResult,
    ExtractionReviewState,
    ExtractionSource,
)
from bit_crawler.extractors.protocol import BaseExtractor

_NEWS_ROUTE_FAMILY = "Show_edu_news"
_NEWS_PATH_PATTERN = r"^/Show_edu_news/[1-9][0-9]*/[1-9][0-9]*/[1-9][0-9]*/?$"

_TITLE_SELECTOR = "#ContentPlaceHolder_MainBody_Edu_ctitle"
_BODY_SELECTOR = "#ContentPlaceHolder_MainBody_Edu_lblPublishedContent"


class NewsExtractor(BaseExtractor):
    """Deterministic detail extractor for News routes."""

    extractor_id: str = "news"
    extractor_version: str = "1.0.0"
    entity_type: EntityType = EntityType.NEWS

    def extract(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> ExtractionResult:
        verify_source_hash(source, NewsExtractionError)
        validate_route(
            source,
            expected_family=_NEWS_ROUTE_FAMILY,
            path_pattern=_NEWS_PATH_PATTERN,
            error_cls=NewsExtractionError,
        )

        soup = BeautifulSoup(source.raw_html, "lxml")

        title_node = soup.select_one(_TITLE_SELECTOR)
        if not isinstance(title_node, Tag):
            raise NewsExtractionError(f"Title selector {_TITLE_SELECTOR!r} not found")

        title = normalize_text(title_node.get_text(" ", strip=True))
        if not title:
            raise NewsExtractionError("News title is empty")

        body_node = soup.select_one(_BODY_SELECTOR)
        if not isinstance(body_node, Tag):
            raise NewsExtractionError(f"Body selector {_BODY_SELECTOR!r} not found")

        sanitized_body = sanitize_node(body_node)
        body_html = str(sanitized_body)
        source_links = extract_node_source_links(
            sanitized_body, source_url=source.source_url
        )

        provenance = self.build_provenance(source, extracted_at=extracted_at)
        digest = hashlib.sha256(source.source_url.encode("utf-8")).hexdigest()
        news_id = f"news-{digest}"
        slug = f"news-{digest[:16]}"

        entity: dict[str, Any] = {
            "id": news_id,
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

        return ExtractionResult(
            entity_type=self.entity_type,
            entity=entity,
            confidence=ExtractionConfidence.HIGH,
            review_state=ExtractionReviewState.ACCEPTED,
            review_reasons=(),
        )

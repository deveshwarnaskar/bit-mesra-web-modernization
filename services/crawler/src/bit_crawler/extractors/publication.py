"""Deterministic PublicationListingExtractor for publication routes (CRAWL-024)."""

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
from bit_crawler.extractors.errors import PublicationExtractionError
from bit_crawler.extractors.models import (
    EntityType,
    ExtractionConfidence,
    ExtractionResult,
    ExtractionReviewState,
    ExtractionSource,
)
from bit_crawler.extractors.protocol import BaseBatchExtractor

_PUBLICATION_ROUTE_FAMILY = "publication"
_PUBLICATION_PATH_PATTERN = r"^/publication/Details/[1-9][0-9]*/[1-9][0-9]*/?$"


class PublicationListingExtractor(BaseBatchExtractor):
    """Deterministic batch extractor for Publication listing routes."""

    extractor_id: str = "publication"
    extractor_version: str = "1.0.0"
    entity_type: EntityType = EntityType.PUBLICATION

    def extract_many(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> tuple[ExtractionResult, ...]:
        verify_source_hash(source, PublicationExtractionError)
        validate_route(
            source,
            expected_family=_PUBLICATION_ROUTE_FAMILY,
            path_pattern=_PUBLICATION_PATH_PATTERN,
            error_cls=PublicationExtractionError,
        )

        soup = BeautifulSoup(source.raw_html, "lxml")
        category_cards = soup.select("#accordion > .card")

        provenance = self.build_provenance(source, extracted_at=extracted_at)
        results: list[ExtractionResult] = []

        cat_count = 0
        for cat_idx, card in enumerate(category_cards):
            cat_header = card.select_one(".card-header .acdn-title")
            category_label: str | None = None
            if isinstance(cat_header, Tag):
                label_text = normalize_text(cat_header.get_text(" ", strip=True))
                if label_text:
                    category_label = label_text

            records = card.select(".card-body ul.custombullet-list > li")
            for rec_idx, li in enumerate(records):
                citation_text = normalize_text(li.get_text(" ", strip=True))
                if not citation_text:
                    continue

                cat_count += 1
                sanitized_li = sanitize_node(li)
                body_html = str(sanitized_li)
                source_links = extract_node_source_links(
                    sanitized_li, source_url=source.source_url
                )

                b_nodes = [
                    normalize_text(b.get_text(" ", strip=True))
                    for b in li.find_all("b")
                ]
                non_empty_b = [b for b in b_nodes if b]

                authors_text: str | None = None
                year_label: str | None = None

                if len(non_empty_b) >= 1:
                    authors_text = non_empty_b[0]
                if len(non_empty_b) >= 2:
                    year_label = non_empty_b[-1]

                review_reasons: list[str] = []
                if category_label is None:
                    review_reasons.append("publication-category-missing")
                    confidence = ExtractionConfidence.MEDIUM
                    review_state = ExtractionReviewState.REVIEW_REQUIRED
                else:
                    confidence = ExtractionConfidence.HIGH
                    review_state = ExtractionReviewState.ACCEPTED

                canonical_key = (
                    f"{source.source_url}\0{cat_idx}\0{rec_idx}\0{citation_text}"
                )
                digest = hashlib.sha256(canonical_key.encode("utf-8")).hexdigest()
                pub_id = f"publication-{digest}"
                slug = f"publication-{digest[:16]}"

                section: dict[str, Any] = {"bodyHtml": body_html, "order": 0}
                if category_label:
                    section["heading"] = category_label

                entity: dict[str, Any] = {
                    "id": pub_id,
                    "slug": slug,
                    "entityType": self.entity_type.value,
                    "title": citation_text,
                    "citationText": citation_text,
                    "bodyHtml": body_html,
                    "contentSections": [section],
                    "sourceLinks": source_links,
                    "status": "current",
                    "tags": [],
                    "audienceIds": [],
                    "provenance": [provenance.model_dump(mode="json", by_alias=True)],
                }
                if category_label:
                    entity["categoryLabel"] = category_label
                if authors_text:
                    entity["authorsText"] = authors_text
                if year_label:
                    entity["yearLabel"] = year_label

                result = ExtractionResult(
                    entity_type=self.entity_type,
                    entity=entity,
                    confidence=confidence,
                    review_state=review_state,
                    review_reasons=tuple(review_reasons),
                )
                results.append(result)

        if cat_count == 0:
            raise PublicationExtractionError(
                "No meaningful publication records found in page"
            )

        return tuple(results)

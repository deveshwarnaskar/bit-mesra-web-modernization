"""Deterministic offline DocumentWrapper extractor (CRAWL-024B).

Converts document wrapper HTML pages (/view/files/*, /tender/files/*)
into Document entities without fetching binaries or guessing MIME/body.
"""

from __future__ import annotations

import hashlib
import re
from datetime import datetime
from typing import Any
from urllib.parse import quote, unquote, urljoin, urlsplit

from bs4 import BeautifulSoup

from bit_crawler.classification.classifier import classify_url
from bit_crawler.extractors.errors import DocumentWrapperExtractionError
from bit_crawler.extractors.models import (
    EntityType,
    ExtractionConfidence,
    ExtractionResult,
    ExtractionReviewState,
    ExtractionSource,
)
from bit_crawler.extractors.protocol import BaseExtractor
from bit_crawler.registry.enums import UrlClassification

_VIEW_PATH_RE = re.compile(r"^/view/files/[0-9A-Fa-f]+/?$")
_TENDER_PATH_RE = re.compile(r"^/tender/files/[1-9][0-9]*/?$")
_BOILERPLATE_TITLES = frozenset({"bit mesra | a deemed university"})
_URL_SAFE_CHARS = ":/?&=#%+;,@!$'()*[]-._~"


class DocumentWrapperExtractor(BaseExtractor):
    """Extractor for HTML pages containing embedded document objects."""

    extractor_id: str = "document-wrapper"
    extractor_version: str = "1.0.0"
    entity_type: EntityType = EntityType.DOCUMENT

    def extract(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> ExtractionResult:
        """Extract a Document entity from an HTML document wrapper snapshot.

        Args:
            source: Raw HTML extraction source evidence.
            extracted_at: Timezone-aware extraction timestamp.

        Returns:
            ExtractionResult containing the normalized Document entity.

        Raises:
            DocumentWrapperExtractionError: On SHA mismatch, route mismatch,
                missing/ambiguous document target, or missing title.
        """
        # 1. Source Integrity Check
        computed_sha = hashlib.sha256(source.raw_html).hexdigest()
        if computed_sha.lower() != source.source_sha256.lower():
            raise DocumentWrapperExtractionError(
                f"Source raw_html SHA256 ({computed_sha}) does not match "
                f"source_sha256 ({source.source_sha256})"
            )

        # 2. Route Validation
        path = urlsplit(source.source_url).path
        expected_route_family: str | None = None
        if _VIEW_PATH_RE.fullmatch(path):
            expected_route_family = "view"
        elif _TENDER_PATH_RE.fullmatch(path):
            expected_route_family = "tender"
        else:
            raise DocumentWrapperExtractionError(
                f"URL path {path!r} does not match supported route patterns"
            )

        if (
            source.route_family is not None
            and source.route_family != expected_route_family
        ):
            raise DocumentWrapperExtractionError(
                f"Route family mismatch: source.route_family "
                f"({source.route_family!r}) does not match expected route family "
                f"({expected_route_family!r})"
            )

        # 3. Target Extraction and Classification
        soup = BeautifulSoup(source.raw_html, "lxml")
        objects = soup.find_all("object")
        valid_targets: list[str] = []

        for obj in objects:
            data_attr = obj.get("data")
            if not isinstance(data_attr, str):
                continue
            raw_data = data_attr.strip()
            if not raw_data:
                continue

            resolved_url = urljoin(source.source_url, raw_data)
            normalized_url = quote(resolved_url, safe=_URL_SAFE_CHARS)
            classification_decision = classify_url(normalized_url)
            if classification_decision.classification == UrlClassification.DOCUMENT:
                valid_targets.append(normalized_url)

        if not valid_targets:
            raise DocumentWrapperExtractionError(
                "Zero valid document targets found in object[data] elements"
            )

        # Collapse exact duplicate resolved targets for ambiguity checking
        distinct_targets: list[str] = []
        for t in valid_targets:
            if t not in distinct_targets:
                distinct_targets.append(t)

        if len(distinct_targets) > 1:
            raise DocumentWrapperExtractionError(
                f"Ambiguous wrapper: found {len(distinct_targets)} distinct "
                f"document targets: {distinct_targets}"
            )

        original_url = distinct_targets[0]

        # 4. Title Extraction
        title: str | None = None
        title_from_filename = False

        if soup.title and soup.title.string:
            raw_title = soup.title.get_text()
            normalized_title = " ".join(raw_title.split())
            if (
                normalized_title
                and normalized_title.strip().lower() not in _BOILERPLATE_TITLES
            ):
                title = normalized_title

        # Filename calculation
        target_path = urlsplit(original_url).path
        filename_segment = target_path.rsplit("/", 1)[-1]
        decoded_filename = unquote(filename_segment).strip()
        filename: str | None = decoded_filename if decoded_filename else None

        if title is None:
            if filename:
                title = filename
                title_from_filename = True
            else:
                raise DocumentWrapperExtractionError(
                    "Missing title: wrapper title is missing or boilerplate, "
                    "and target filename is empty"
                )

        # 5. Identity Construction
        digest = hashlib.sha256(source.source_url.encode("utf-8")).hexdigest()
        entity_id = f"document-{digest}"
        entity_slug = f"document-{digest[:16]}"

        # 6. Build Entity Dictionary
        provenance = self.build_provenance(source, extracted_at=extracted_at)

        entity: dict[str, Any] = {
            "id": entity_id,
            "slug": entity_slug,
            "entityType": "document",
            "title": title,
            "provenance": [provenance],
            "status": "current",
            "tags": [],
            "audienceIds": [],
            "originalUrl": original_url,
            "sourcePageUrls": [source.source_url],
        }

        if filename:
            entity["filename"] = filename

        # 7. Confidence & Review State
        if title_from_filename:
            confidence = ExtractionConfidence.MEDIUM
            review_state = ExtractionReviewState.REVIEW_REQUIRED
            review_reasons = ("document-title-fallback-filename",)
        else:
            confidence = ExtractionConfidence.HIGH
            review_state = ExtractionReviewState.ACCEPTED
            review_reasons = ()

        return ExtractionResult(
            entity_type=self.entity_type,
            entity=entity,
            confidence=confidence,
            review_state=review_state,
            review_reasons=review_reasons,
        )

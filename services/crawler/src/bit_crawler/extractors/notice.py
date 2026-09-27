"""Deterministic offline current-updates / Notice batch extractor (CRAWL-022).

This module extracts individual notice rows from current-updates listing pages
into normalized Notice entities without network access, database access,
LLM rewriting, summarization, shortening, guessing, or pretending that one
listing page is a single Notice.
"""

from __future__ import annotations

import copy
import hashlib
import re
from datetime import datetime
from typing import Any
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, Tag

from bit_crawler.classification.classifier import classify_url
from bit_crawler.extractors.errors import NoticeExtractionError
from bit_crawler.extractors.models import (
    EntityType,
    ExtractionConfidence,
    ExtractionResult,
    ExtractionReviewState,
    ExtractionSource,
)
from bit_crawler.extractors.protocol import BaseBatchExtractor
from bit_crawler.normalization.url import UrlNormalizationResult, normalize_url
from bit_crawler.registry.enums import UrlClassification

_ROUTE_PATTERN = re.compile(r"^/updates/current/[1-9][0-9]*/?$")
_MAKE_POPUP_RE = re.compile(r"""makePopUp\s*\(\s*(['"])(.*?)\1""")
_ACTIVE_TAGS = ("script", "style", "noscript", "template")
_URL_ATTRIBUTES = ("href", "src", "action", "formaction", "xlink:href")


def _normalize_text(value: str) -> str:
    """Collapse source whitespace without rewriting visible words."""
    return " ".join(value.split())


def _is_dangerous_url_attribute(value: object) -> bool:
    """Return True for active URL schemes that must not survive body sanitization."""
    if isinstance(value, list):
        candidate = " ".join(str(item) for item in value)
    else:
        candidate = str(value)
    lowered = candidate.strip().lower()
    return (
        lowered.startswith("javascript:")
        or lowered.startswith("vbscript:")
        or lowered.startswith("data:text/html")
    )


def _verify_source_hash(source: ExtractionSource) -> None:
    actual = hashlib.sha256(source.raw_html).hexdigest()
    if actual.casefold() != source.source_sha256.casefold():
        raise NoticeExtractionError(
            "source_sha256 does not match the supplied raw_html bytes"
        )


def _validate_route(source: ExtractionSource) -> None:
    if source.route_family is not None and source.route_family != "updates":
        raise NoticeExtractionError(
            f"Unsupported route_family '{source.route_family}'; "
            "Notice extractor only supports 'updates'"
        )
    parsed = urlsplit(source.source_url)
    if parsed.query:
        raise NoticeExtractionError(
            f"Unsupported query string '{parsed.query}' in Notice URL; "
            "query must be empty"
        )
    path = parsed.path
    if not _ROUTE_PATTERN.match(path):
        raise NoticeExtractionError(
            f"Unsupported Notice URL path '{path}'; only exact "
            "/updates/current/<positive-integer> paths without query parameters "
            "are supported"
        )


def _sanitize_row(source_node: Tag, row_idx: int) -> tuple[Tag, str, str]:
    """Deep-copy and sanitize one selected row deterministically."""
    node = copy.deepcopy(source_node)

    for blocked in list(node.find_all(_ACTIVE_TAGS)):
        blocked.decompose()

    elements = [node, *node.find_all(True)]
    for element in elements:
        for attribute in list(element.attrs):
            lowered = attribute.lower()
            if lowered.startswith("on") or lowered == "srcdoc":
                del element.attrs[attribute]
                continue
            if lowered in _URL_ATTRIBUTES and _is_dangerous_url_attribute(
                element.attrs[attribute]
            ):
                del element.attrs[attribute]

    body_html = str(node)
    plain_text = _normalize_text(node.get_text(" ", strip=True))
    if not plain_text:
        raise NoticeExtractionError(
            f"Row {row_idx} has no visible text after sanitization"
        )
    return node, body_html, plain_text


def _classify_normalized_target(
    destination: str, norm_result: UrlNormalizationResult
) -> str:
    decision = classify_url(destination, normalization_result=norm_result)
    classification = decision.classification

    if classification in {
        UrlClassification.PAGE,
        UrlClassification.LEGACY_TEMPLATE_JUNK_CANDIDATE,
    }:
        return "internal"
    if classification in {
        UrlClassification.EXTERNAL_REFERENCE,
        UrlClassification.EXTERNAL_SERVICE,
    }:
        return "external"
    if classification == UrlClassification.DOCUMENT:
        return "document"
    if classification == UrlClassification.ASSET:
        return "asset"
    return "other"


class NoticeListingExtractor(BaseBatchExtractor):
    """Deterministic batch extractor for current-updates notice listings."""

    extractor_id: str = "notice"
    extractor_version: str = "1.0.0"
    entity_type: EntityType = EntityType.NOTICE

    def extract_many(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> tuple[ExtractionResult, ...]:
        """Extract individual Notice entities from a current-updates listing page."""
        _verify_source_hash(source)
        _validate_route(source)

        soup = BeautifulSoup(source.raw_html, "lxml")
        candidate_rows = soup.select(".news-list-block .news-list-item")
        if not candidate_rows:
            raise NoticeExtractionError(
                "No candidate .news-list-block .news-list-item rows found in page"
            )

        provenance = self.build_provenance(source, extracted_at=extracted_at)

        seen_canonical_keys: set[str] = set()
        results: list[ExtractionResult] = []

        for row_idx, row in enumerate(candidate_rows):
            a_tag = row.select_one(".news-title a")
            date_tag = row.select_one(".news-date")

            if a_tag is None or date_tag is None:
                raise NoticeExtractionError(
                    f"Row {row_idx} is missing required selector "
                    "(.news-title a or .news-date)"
                )

            # Title
            title_text = _normalize_text(a_tag.get_text(" ", strip=True))
            if not title_text:
                raise NoticeExtractionError(
                    f"Row {row_idx} has empty title in .news-title a"
                )

            # Date
            raw_date_text = _normalize_text(date_tag.get_text(" ", strip=True))
            date_missing = not bool(raw_date_text)
            source_date_label = raw_date_text if raw_date_text else None

            # Target resolution
            raw_target: str | None = None
            href = a_tag.get("href")
            if href is not None and isinstance(href, str) and href.strip():
                raw_target = href.strip()
            else:
                onclick = a_tag.get("onclick")
                if onclick is not None and isinstance(onclick, str):
                    match = _MAKE_POPUP_RE.search(onclick)
                    if match:
                        raw_target = match.group(2).strip()

            target_missing = False
            unsafe_scheme = False
            target_malformed = False
            resolved_target: str | None = None
            link_kind = "other"

            if raw_target is None or not raw_target:
                target_missing = True
                target_key = ""
            else:
                resolved = urljoin(source.source_url, raw_target)
                parsed_scheme = urlsplit(resolved).scheme.lower()
                if parsed_scheme not in ("http", "https"):
                    unsafe_scheme = True
                    target_key = resolved if resolved else raw_target
                else:
                    resolved_target = resolved
                    target_key = resolved_target

                    norm_result = normalize_url(resolved_target)
                    if (
                        norm_result.review_required
                        or norm_result.normalized_url is None
                    ):
                        target_malformed = True
                        link_kind = "other"
                    else:
                        link_kind = _classify_normalized_target(
                            resolved_target, norm_result
                        )

            # Canonical key & Dedup
            canonical_key = f"{title_text}\0{source_date_label or ''}\0{target_key}"
            if canonical_key in seen_canonical_keys:
                continue
            seen_canonical_keys.add(canonical_key)

            # Row sanitization
            _, body_html, _ = _sanitize_row(row, row_idx)

            # Source links
            source_links: list[dict[str, str]] = []
            if resolved_target is not None and not unsafe_scheme and not target_missing:
                link_item: dict[str, str] = {
                    "url": resolved_target,
                    "kind": link_kind,
                    "text": title_text,
                }
                anchor_title = a_tag.get("title")
                if anchor_title is not None:
                    if isinstance(anchor_title, list):
                        norm_title_attr = _normalize_text(
                            " ".join(str(v) for v in anchor_title)
                        )
                    else:
                        norm_title_attr = _normalize_text(str(anchor_title))
                    if norm_title_attr:
                        link_item["title"] = norm_title_attr
                source_links.append(link_item)

            # Confidence and review reasons
            review_reasons: list[str] = []
            if date_missing:
                review_reasons.append("notice-date-missing")
            if target_missing:
                review_reasons.append("notice-target-missing")
            elif unsafe_scheme:
                review_reasons.append("notice-target-unsafe-scheme")
            elif target_malformed:
                review_reasons.append("notice-target-malformed")

            if not review_reasons:
                confidence = ExtractionConfidence.HIGH
                review_state = ExtractionReviewState.ACCEPTED
            else:
                review_state = ExtractionReviewState.REVIEW_REQUIRED
                if target_missing or unsafe_scheme or target_malformed:
                    confidence = ExtractionConfidence.LOW
                else:
                    confidence = ExtractionConfidence.MEDIUM

            # Identity
            digest = hashlib.sha256(canonical_key.encode("utf-8")).hexdigest()
            notice_id = f"notice-{digest}"
            slug = f"notice-{digest[:16]}"

            entity: dict[str, Any] = {
                "id": notice_id,
                "slug": slug,
                "entityType": "notice",
                "title": title_text,
                "bodyHtml": body_html,
                "contentSections": [
                    {
                        "bodyHtml": body_html,
                        "order": 0,
                    }
                ],
                "sourceLinks": source_links,
                "status": "current",
                "tags": [],
                "audienceIds": [],
                "provenance": [provenance],
            }
            if source_date_label:
                entity["sourceDateLabel"] = source_date_label

            result = ExtractionResult(
                entity_type=self.entity_type,
                entity=entity,
                confidence=confidence,
                review_state=review_state,
                review_reasons=tuple(review_reasons),
            )
            results.append(result)

        return tuple(results)

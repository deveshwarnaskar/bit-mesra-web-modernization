"""Deterministic offline Program / Course detail extractor (CRAWL-023).

This module extracts individual BIT public course/programme detail pages into the
shared Program entity contract without network access, database access,
LLM rewriting, summarization, shortening, invented IDs, or duplicate Program entities.
"""

from __future__ import annotations

import copy
import hashlib
import re
from collections.abc import Sequence
from datetime import datetime
from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup, Tag

from bit_crawler.classification.classifier import classify_url
from bit_crawler.extractors.errors import ProgramExtractionError
from bit_crawler.extractors.models import (
    EntityType,
    ExtractionConfidence,
    ExtractionResult,
    ExtractionReviewState,
    ExtractionSource,
)
from bit_crawler.extractors.protocol import BaseExtractor
from bit_crawler.links.extractor import extract_links
from bit_crawler.registry.enums import UrlClassification
from bit_crawler.scope.policy import DOCUMENT_EXTENSIONS

_ROUTE_PATTERN = re.compile(r"^/course/details/[1-9][0-9]*/(UG|PG)/[1-9][0-9]*/?$")
_ACTIVE_TAGS = ("script", "style", "noscript", "template")
_URL_ATTRIBUTES = ("href", "src", "action", "formaction", "xlink:href")
_AUXILIARY_HEADINGS = (
    "Eligibility Criteria",
    "Important Dates",
    "Fee Structure",
)
_SECONDARY_TITLE_PREFIX = "Course Details - "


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
        raise ProgramExtractionError(
            "source_sha256 does not match the supplied raw_html bytes"
        )


def _validate_route(source: ExtractionSource) -> None:
    if source.route_family is not None and source.route_family != "course":
        raise ProgramExtractionError(
            f"Unsupported route_family '{source.route_family}'; "
            "Program extractor only supports 'course'"
        )
    parsed = urlsplit(source.source_url)
    if parsed.query:
        raise ProgramExtractionError(
            "Query strings are prohibited on Program detail URLs: "
            f"'{source.source_url}'"
        )
    path = parsed.path
    if not _ROUTE_PATTERN.match(path):
        raise ProgramExtractionError(
            f"Unsupported Program detail URL path '{path}'; only individual "
            "/course/details/<campus>/(UG|PG)/<id> detail URLs are supported"
        )


def _derive_title(soup: BeautifulSoup) -> tuple[str, bool]:
    """Derive program title via primary or secondary selector.

    Primary: h1.about-desc normalized visible text.
    Secondary: .page-title normalized text starting exactly 'Course Details - '.

    Returns (title, used_secondary).
    Raises ProgramExtractionError if neither yields a meaningful title.
    """
    primary_node = soup.select_one("h1.about-desc")
    if isinstance(primary_node, Tag):
        title = _normalize_text(primary_node.get_text(" ", strip=True))
        if title:
            return title, False

    page_title_node = soup.select_one(".page-title")
    if isinstance(page_title_node, Tag):
        raw_title = _normalize_text(page_title_node.get_text(" ", strip=True))
        if raw_title.startswith(_SECONDARY_TITLE_PREFIX):
            title = _normalize_text(raw_title[len(_SECONDARY_TITLE_PREFIX) :])
            if title:
                return title, True

    raise ProgramExtractionError(
        "Program title could not be derived from primary h1.about-desc or "
        "secondary .page-title selectors"
    )


def _sanitize_node(source_node: Tag) -> tuple[Tag, str, str]:
    """Deep-copy and sanitize one selected source fragment deterministically."""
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
    return node, body_html, plain_text


def _source_link_kind(destination: str) -> str:
    """Map classified URL to contract sourceLink kind."""
    decision = classify_url(destination)
    classification = decision.classification

    if classification == UrlClassification.MALFORMED and decision.reasons == (
        "space_character",
    ):
        suffix = PurePosixPath(unquote(urlsplit(destination).path)).suffix.casefold()
        if suffix in DOCUMENT_EXTENSIONS:
            return "document"
        return "other"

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


def _extract_source_links(
    sanitized_nodes: Sequence[Tag], *, source_url: str
) -> list[dict[str, str]]:
    """Extract only links inside selected content fragments in document order."""
    result: list[dict[str, str]] = []
    for node in sanitized_nodes:
        anchors = [a for a in node.find_all("a") if a.has_attr("href")]
        if not anchors:
            continue
        extracted = extract_links(str(node), source_url=source_url)
        if len(anchors) != len(extracted):
            raise ProgramExtractionError(
                "fragment anchor count diverged during deterministic link extraction"
            )

        for anchor, link in zip(anchors, extracted, strict=True):
            item: dict[str, str] = {
                "url": link.resolved_destination,
                "kind": _source_link_kind(link.resolved_destination),
            }
            if link.anchor_text:
                item["text"] = link.anchor_text

            label_value = anchor.get("aria-label") or anchor.get("label")
            if label_value is not None:
                if isinstance(label_value, list):
                    label = _normalize_text(" ".join(str(v) for v in label_value))
                else:
                    label = _normalize_text(str(label_value))
                if label:
                    item["label"] = label

            title_value = anchor.get("title")
            if title_value is not None:
                if isinstance(title_value, list):
                    title = _normalize_text(" ".join(str(v) for v in title_value))
                else:
                    title = _normalize_text(str(title_value))
                if title:
                    item["title"] = title

            result.append(item)
    return result


def _stable_identity(source_url: str) -> tuple[str, str]:
    digest = hashlib.sha256(source_url.encode("utf-8")).hexdigest()
    return f"program-{digest}", f"program-{digest[:16]}"


class ProgramExtractor(BaseExtractor):
    """Offline Program detail extractor using reviewed Gate-3 source patterns."""

    @property
    def extractor_id(self) -> str:
        return "program"

    @property
    def extractor_version(self) -> str:
        return "1.0.0"

    @property
    def entity_type(self) -> EntityType:
        return EntityType.PROGRAM

    def extract(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> ExtractionResult:
        _verify_source_hash(source)
        _validate_route(source)

        soup = BeautifulSoup(source.raw_html, "lxml")
        title, used_secondary = _derive_title(soup)

        # 1. Required main narrative: [id$="dv_course_details"]
        main_node = soup.select_one('[id$="dv_course_details"]')
        if not isinstance(main_node, Tag):
            raise ProgramExtractionError(
                "Main narrative container [id$='dv_course_details'] not found in "
                "HTML snapshot"
            )
        sanitized_main, main_body_html, main_text = _sanitize_node(main_node)
        if not main_text:
            raise ProgramExtractionError(
                "Main narrative container has no visible text after sanitization"
            )

        fragments: list[tuple[Tag, str, str | None]] = [
            (sanitized_main, main_body_html, None)
        ]

        # 2. Optional programme syllabus block: .course-syllabus > .row.mt-50.mb-50
        syl_node = soup.select_one(".course-syllabus > .row.mt-50.mb-50")
        if isinstance(syl_node, Tag):
            # Include only if it contains meaningful content (links or visible text)
            if syl_node.find_all("a") or _normalize_text(
                syl_node.get_text(" ", strip=True)
            ):
                sanitized_syl, syl_body_html, _ = _sanitize_node(syl_node)
                fragments.append((sanitized_syl, syl_body_html, None))

        # 3. Optional auxiliary programme cards: nearest .card for each h3.acdn-title
        for heading in _AUXILIARY_HEADINGS:
            for h3 in soup.select("h3.acdn-title"):
                if _normalize_text(h3.get_text(" ", strip=True)) == heading:
                    card = h3.find_parent(class_="card")
                    if isinstance(card, Tag):
                        sanitized_card, card_body_html, _ = _sanitize_node(card)
                        fragments.append((sanitized_card, card_body_html, heading))
                    break

        body_html = "\n".join(frag_html for _, frag_html, _ in fragments)

        content_sections: list[dict[str, object]] = []
        for idx, (_, frag_html, frag_heading) in enumerate(fragments):
            section: dict[str, object] = {
                "bodyHtml": frag_html,
                "order": idx,
            }
            if frag_heading is not None:
                section["heading"] = frag_heading
            content_sections.append(section)

        source_links = _extract_source_links(
            [node for node, _, _ in fragments],
            source_url=source.source_url,
        )

        review_reasons: list[str] = []
        if used_secondary:
            confidence = ExtractionConfidence.MEDIUM
            review_state = ExtractionReviewState.REVIEW_REQUIRED
            review_reasons.append("program-title-secondary-selector")
        else:
            confidence = ExtractionConfidence.HIGH
            review_state = ExtractionReviewState.ACCEPTED

        entity_id, slug = _stable_identity(source.source_url)
        provenance = self.build_provenance(
            source, extracted_at=extracted_at
        ).model_dump(mode="json", by_alias=True)

        entity: dict[str, object] = {
            "id": entity_id,
            "slug": slug,
            "entityType": self.entity_type.value,
            "title": title,
            "provenance": [provenance],
            "status": "current",
            "tags": [],
            "audienceIds": [],
            "bodyHtml": body_html,
            "contentSections": content_sections,
            "sourceLinks": source_links,
        }

        return ExtractionResult(
            entity_type=self.entity_type,
            entity=entity,
            confidence=confidence,
            review_state=review_state,
            review_reasons=tuple(review_reasons),
        )


__all__ = ["ProgramExtractor"]

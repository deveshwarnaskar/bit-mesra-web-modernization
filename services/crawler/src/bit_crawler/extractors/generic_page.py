"""Deterministic offline GenericPage extractor (CRAWL-019).

This module converts one captured public HTML snapshot into the shared
GenericPage contract without network access, database access, LLM rewriting,
or route-specific entity interpretation.
"""

from __future__ import annotations

import copy
import hashlib
import re
from datetime import datetime
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, NavigableString, Tag

from bit_crawler.classification.classifier import classify_url
from bit_crawler.extractors.errors import GenericPageExtractionError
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

_MAIN_CONTENT_SELECTORS = (
    '[id$="lblPublishedContent"]',
    ".tab-content.card",
    "main",
    "article",
    '[role="main"]',
)
_BOILERPLATE_TITLES = frozenset({"bit mesra | a deemed university"})
_PLACEHOLDER_TEXT = "there is no published content"
_ACTIVE_TAGS = (
    "script",
    "style",
    "noscript",
    "template",
    "head",
    "title",
    "meta",
    "link",
)
_URL_ATTRIBUTES = ("href", "src", "action", "formaction", "xlink:href")
_BREADCRUMB_SPLIT_RE = re.compile(r"\s*(?:>>|»|›)\s*")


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


def _try_sanitize_node(source_node: Tag) -> tuple[Tag, str, str] | None:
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
    if not plain_text:
        return None
    return node, body_html, plain_text


def _sanitize_node(source_node: Tag) -> tuple[Tag, str, str]:
    """Deep-copy and sanitize one selected source fragment deterministically."""
    result = _try_sanitize_node(source_node)
    if result is None:
        raise GenericPageExtractionError(
            "selected content has no visible text after sanitization"
        )
    return result


def _select_main_content(
    soup: BeautifulSoup,
) -> tuple[Tag, str, str, str, bool]:
    """Choose first meaningful main-body candidate from reviewed source patterns."""
    for selector in _MAIN_CONTENT_SELECTORS:
        node = soup.select_one(selector)
        if isinstance(node, Tag):
            sanitized = _try_sanitize_node(node)
            if sanitized is not None:
                sanitized_node, body_html, plain_text = sanitized
                return sanitized_node, body_html, plain_text, selector, False

    fallback_candidates: list[tuple[Tag | None, str]] = [
        (soup.body, "body"),
        (soup.html, "html"),
    ]
    first = soup.find(True)
    if isinstance(first, Tag):
        fallback_candidates.append((first, first.name))

    for node, selector_name in fallback_candidates:
        if isinstance(node, Tag):
            sanitized = _try_sanitize_node(node)
            if sanitized is not None:
                sanitized_node, body_html, plain_text = sanitized
                return sanitized_node, body_html, plain_text, selector_name, True

    raise GenericPageExtractionError(
        "selected content has no visible text after sanitization"
    )


def _breadcrumb_title_container(soup: BeautifulSoup) -> Tag | None:
    for selector in (
        ".breadcrumbs-inner .page-title",
        ".rs-breadcrumbs .page-title",
        ".page-title",
    ):
        node = soup.select_one(selector)
        if isinstance(node, Tag):
            return node
    return None


def _append_text_breadcrumbs(
    result: list[dict[str, str]],
    text: str,
    *,
    follows_link: bool,
) -> bool:
    """Append textual breadcrumb segments and return whether anything was added."""
    normalized = _normalize_text(text.replace("\xa0", " "))
    if not normalized:
        return False

    pieces = _BREADCRUMB_SPLIT_RE.split(normalized)
    added = False
    for index, piece in enumerate(pieces):
        label = _normalize_text(piece)
        if follows_link and index == 0:
            label = re.sub(r"^-\s*", "", label, count=1)
            label = _normalize_text(label)
        if label:
            result.append({"label": label})
            added = True
    return added


def _extract_breadcrumbs(
    soup: BeautifulSoup, *, source_url: str
) -> list[dict[str, str]]:
    """Extract source-order breadcrumb evidence without fabricating missing crumbs."""
    container = _breadcrumb_title_container(soup)
    if container is None:
        return []

    crumbs: list[dict[str, str]] = []
    previous_was_link = False

    def walk(node: Tag) -> None:
        nonlocal previous_was_link
        for child in node.children:
            if isinstance(child, NavigableString):
                if _append_text_breadcrumbs(
                    crumbs, str(child), follows_link=previous_was_link
                ):
                    previous_was_link = False
                continue

            if not isinstance(child, Tag):
                continue

            if child.name == "a":
                label = _normalize_text(child.get_text(" ", strip=True))
                raw_href_value = child.get("href")
                if label:
                    crumb: dict[str, str] = {"label": label}
                    if raw_href_value is not None:
                        if isinstance(raw_href_value, list):
                            raw_href = " ".join(str(v) for v in raw_href_value)
                        else:
                            raw_href = str(raw_href_value)
                        crumb["rawHref"] = raw_href
                        if raw_href:
                            crumb["url"] = urljoin(source_url, raw_href)
                    crumbs.append(crumb)
                    previous_was_link = True
                continue

            walk(child)

    walk(container)
    return crumbs


def _meaningful_document_title(soup: BeautifulSoup) -> str | None:
    if soup.title is None:
        return None
    value = _normalize_text(soup.title.get_text(" ", strip=True))
    if not value:
        return None
    if value.casefold() in _BOILERPLATE_TITLES:
        return None
    return value


def _derive_title(
    soup: BeautifulSoup,
    *,
    main_node: Tag,
    breadcrumbs: list[dict[str, str]],
    source_url: str,
) -> tuple[str, bool]:
    """Return a source-derived title and whether source-URL fallback was required."""
    document_title = _meaningful_document_title(soup)
    if document_title:
        return document_title, False

    if breadcrumbs:
        trailing_label = breadcrumbs[-1].get("label", "")
        if trailing_label:
            return trailing_label, False

    for heading_name in ("h1", "h2", "h3"):
        heading = main_node.find(heading_name)
        if isinstance(heading, Tag):
            value = _normalize_text(heading.get_text(" ", strip=True))
            if value:
                return value, False

    return source_url, True


def _source_link_kind(destination: str) -> str:
    decision = classify_url(destination)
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


def _extract_source_links(main_node: Tag, *, source_url: str) -> list[dict[str, str]]:
    """Extract only links inside selected content, preserving source order."""
    anchors = [a for a in main_node.find_all("a") if a.has_attr("href")]
    extracted = extract_links(str(main_node), source_url=source_url)
    if len(anchors) != len(extracted):
        raise GenericPageExtractionError(
            "main-body anchor count diverged during deterministic link extraction"
        )

    result: list[dict[str, str]] = []
    for anchor, link in zip(anchors, extracted, strict=True):
        item: dict[str, str] = {
            "url": link.resolved_destination,
            "kind": _source_link_kind(link.resolved_destination),
        }
        if link.anchor_text:
            item["text"] = link.anchor_text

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
    return f"generic-page-{digest}", f"generic-page-{digest[:16]}"


def _verify_source_hash(source: ExtractionSource) -> None:
    actual = hashlib.sha256(source.raw_html).hexdigest()
    if actual.casefold() != source.source_sha256.casefold():
        raise GenericPageExtractionError(
            "source_sha256 does not match the supplied raw_html bytes"
        )


class GenericPageExtractor(BaseExtractor):
    """Offline GenericPage extractor using reviewed Gate-3 source patterns."""

    @property
    def extractor_id(self) -> str:
        return "generic-page"

    @property
    def extractor_version(self) -> str:
        return "1.0.0"

    @property
    def entity_type(self) -> EntityType:
        return EntityType.GENERIC_PAGE

    def extract(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> ExtractionResult:
        _verify_source_hash(source)

        soup = BeautifulSoup(source.raw_html, "lxml")
        main_node, body_html, plain_text, selector, used_fallback = (
            _select_main_content(soup)
        )

        breadcrumbs = _extract_breadcrumbs(soup, source_url=source.source_url)
        title, used_title_fallback = _derive_title(
            soup,
            main_node=main_node,
            breadcrumbs=breadcrumbs,
            source_url=source.source_url,
        )
        source_links = _extract_source_links(main_node, source_url=source.source_url)

        review_reasons: list[str] = []
        if used_fallback:
            review_reasons.append("main-content-fallback")
        if plain_text.casefold() == _PLACEHOLDER_TEXT:
            review_reasons.append("source-placeholder-no-published-content")
        if used_title_fallback:
            review_reasons.append("title-fallback-source-url")

        if review_reasons:
            confidence = ExtractionConfidence.LOW
            review_state = ExtractionReviewState.REVIEW_REQUIRED
        elif selector == _MAIN_CONTENT_SELECTORS[0]:
            confidence = ExtractionConfidence.HIGH
            review_state = ExtractionReviewState.ACCEPTED
        else:
            confidence = ExtractionConfidence.MEDIUM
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
            "plainText": plain_text,
            "contentSections": [{"bodyHtml": body_html, "order": 0}],
            "sourceLinks": source_links,
            "sourcePath": urlsplit(source.source_url).path or "/",
        }
        if breadcrumbs:
            entity["breadcrumbs"] = breadcrumbs
        if source.route_family is not None:
            entity["routeFamily"] = source.route_family

        return ExtractionResult(
            entity_type=self.entity_type,
            entity=entity,
            confidence=confidence,
            review_state=review_state,
            review_reasons=tuple(review_reasons),
        )


__all__ = ["GenericPageExtractor"]

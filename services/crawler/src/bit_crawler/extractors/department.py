"""Deterministic offline Department extractor (CRAWL-020).

This module extracts top-level academic department landing pages into the
shared Department entity contract without network access, database access,
LLM rewriting, or invented institutional relationships.
"""

from __future__ import annotations

import copy
import hashlib
import re
from datetime import datetime
from urllib.parse import urlsplit

from bs4 import BeautifulSoup, Tag

from bit_crawler.classification.classifier import classify_url
from bit_crawler.extractors.errors import DepartmentExtractionError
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

_ROUTE_PATTERN = re.compile(r"^/edudepartment/[1-9][0-9]*/[1-9][0-9]*/?$")
_BOILERPLATE_TITLES = frozenset({"bit mesra | a deemed university"})
_ACTIVE_TAGS = ("script", "style", "noscript", "template")
_URL_ATTRIBUTES = ("href", "src", "action", "formaction", "xlink:href")
_PRIMARY_SELECTOR = ".course-des-tabs .tab-content"
_SECONDARY_SELECTOR = ".col-lg-8.col-md-12.order-md-2 .card-body"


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
        raise DepartmentExtractionError(
            "source_sha256 does not match the supplied raw_html bytes"
        )


def _validate_route(source: ExtractionSource) -> str:
    if source.route_family is not None and source.route_family != "edudepartment":
        raise DepartmentExtractionError(
            f"Unsupported route_family '{source.route_family}'; "
            "Department extractor only supports 'edudepartment'"
        )
    parsed = urlsplit(source.source_url)
    path = parsed.path
    if not _ROUTE_PATTERN.match(path):
        raise DepartmentExtractionError(
            f"Unsupported Department URL path '{path}'; only top-level "
            "/edudepartment/<campus>/<dept> landing URLs are supported"
        )
    return path


def _meaningful_document_title(soup: BeautifulSoup) -> str | None:
    if soup.title is None:
        return None
    value = _normalize_text(soup.title.get_text(" ", strip=True))
    if not value:
        return None
    if value.casefold() in _BOILERPLATE_TITLES:
        return None
    return value


def _slider_title(soup: BeautifulSoup) -> str | None:
    for slider_node in soup.select(".slider-title"):
        raw_text = slider_node.get_text(" ", strip=True)
        text = _normalize_text(raw_text)
        if not text:
            continue
        prefix = "The Department of "
        if text.startswith(prefix):
            text = text[len(prefix) :].strip()
        if text:
            return text
    return None


def _derive_title(soup: BeautifulSoup) -> str:
    doc_title = _meaningful_document_title(soup)
    if doc_title:
        return doc_title
    slider = _slider_title(soup)
    if slider:
        return slider
    raise DepartmentExtractionError(
        "Department title could not be derived from document title or slider title"
    )


def _select_overview(soup: BeautifulSoup) -> tuple[Tag, bool]:
    primary = soup.select_one(_PRIMARY_SELECTOR)
    if isinstance(primary, Tag):
        return primary, False

    secondary = soup.select_one(_SECONDARY_SELECTOR)
    if isinstance(secondary, Tag):
        return secondary, True

    raise DepartmentExtractionError(
        "Department overview container not found in HTML snapshot"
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
    if not plain_text:
        raise DepartmentExtractionError(
            "selected content has no visible text after sanitization"
        )
    return node, body_html, plain_text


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
        raise DepartmentExtractionError(
            "department overview anchor count diverged during deterministic link "
            "extraction"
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


def _extract_contacts(soup: BeautifulSoup) -> dict[str, str]:
    contacts: dict[str, str] = {}
    footer_desc = soup.select_one(".footer-contact-desc")
    if not isinstance(footer_desc, Tag):
        return contacts

    for inner in footer_desc.select(".contact-inner"):
        title_node = inner.select_one(".contact-title")
        if not isinstance(title_node, Tag):
            continue
        title_label = _normalize_text(title_node.get_text(" ", strip=True)).casefold()

        desc_node = inner.select_one("pre.contact-desc") or inner.select_one(
            ".contact-desc"
        )
        if not isinstance(desc_node, Tag):
            continue
        raw_desc_text = desc_node.get_text()

        if title_label == "address":
            normalized_address = _normalize_text(raw_desc_text)
            if normalized_address:
                contacts["location"] = normalized_address
        elif title_label in {"email address", "email"}:
            normalized_email = _normalize_text(raw_desc_text)
            if normalized_email:
                contacts["contactEmail"] = normalized_email
        elif title_label in {"phone number", "phone"}:
            match = re.search(r"(?i)\bphone\s*:\s*([^\r\n/]+)", raw_desc_text)
            if match:
                phone_candidate = match.group(1).strip()
                fax_match = re.search(r"(?i)\bfax\b", phone_candidate)
                if fax_match:
                    phone_candidate = phone_candidate[: fax_match.start()].strip()
                phone_candidate = _normalize_text(phone_candidate)
                if phone_candidate:
                    contacts["contactPhone"] = phone_candidate

    return contacts


def _stable_identity(source_url: str) -> tuple[str, str]:
    digest = hashlib.sha256(source_url.encode("utf-8")).hexdigest()
    return f"department-{digest}", f"department-{digest[:16]}"


class DepartmentExtractor(BaseExtractor):
    """Offline Department landing extractor using reviewed Gate-3 source patterns."""

    @property
    def extractor_id(self) -> str:
        return "department"

    @property
    def extractor_version(self) -> str:
        return "1.0.0"

    @property
    def entity_type(self) -> EntityType:
        return EntityType.DEPARTMENT

    def extract(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> ExtractionResult:
        _verify_source_hash(source)
        path = _validate_route(source)

        soup = BeautifulSoup(source.raw_html, "lxml")
        title = _derive_title(soup)

        selected_node, used_secondary = _select_overview(soup)
        sanitized_node, body_html, _ = _sanitize_node(selected_node)
        source_links = _extract_source_links(
            sanitized_node, source_url=source.source_url
        )
        contacts = _extract_contacts(soup)

        review_reasons: list[str] = []
        if used_secondary:
            confidence = ExtractionConfidence.MEDIUM
            review_state = ExtractionReviewState.REVIEW_REQUIRED
            review_reasons.append("department-overview-secondary-selector")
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
            "contentSections": [{"bodyHtml": body_html, "order": 0}],
            "sourceLinks": source_links,
            "routeFamily": "edudepartment",
            "sourcePath": path,
        }
        if "contactEmail" in contacts:
            entity["contactEmail"] = contacts["contactEmail"]
        if "contactPhone" in contacts:
            entity["contactPhone"] = contacts["contactPhone"]
        if "location" in contacts:
            entity["location"] = contacts["location"]

        return ExtractionResult(
            entity_type=self.entity_type,
            entity=entity,
            confidence=confidence,
            review_state=review_state,
            review_reasons=tuple(review_reasons),
        )


__all__ = ["DepartmentExtractor"]

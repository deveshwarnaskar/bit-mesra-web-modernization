"""Deterministic offline Person profile extractor (CRAWL-021).

This module extracts individual public faculty and staff profiles into the
shared Person entity contract without network access, database access,
LLM rewriting, summarization, shortening, guessing, enrichment, private
inference, or cross-page identity invention.
"""

from __future__ import annotations

import copy
import hashlib
import re
from datetime import datetime
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup, Tag

from bit_crawler.classification.classifier import classify_url
from bit_crawler.extractors.errors import ProfileExtractionError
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

_ROUTE_PATTERN = re.compile(r"^/Show_profile/[0-9A-Fa-f]+$")
_BOILERPLATE_TITLES = frozenset({"bit mesra | a deemed university"})
_ACTIVE_TAGS = ("script", "style", "noscript", "template")
_URL_ATTRIBUTES = ("href", "src", "action", "formaction", "xlink:href")
_BODY_SELECTOR = ".stylepanel"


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
        raise ProfileExtractionError(
            "source_sha256 does not match the supplied raw_html bytes"
        )


def _validate_route(source: ExtractionSource) -> None:
    if source.route_family is not None and source.route_family != "Show_profile":
        raise ProfileExtractionError(
            f"Unsupported route_family '{source.route_family}'; "
            "Profile extractor only supports 'Show_profile'"
        )
    parsed = urlsplit(source.source_url)
    if parsed.query:
        raise ProfileExtractionError(
            f"Unsupported query string '{parsed.query}' in Profile URL; "
            "query must be empty"
        )
    path = parsed.path
    if not _ROUTE_PATTERN.match(path):
        raise ProfileExtractionError(
            f"Unsupported Profile URL path '{path}'; only exact "
            "/Show_profile/<hex-token> paths without query parameters are supported"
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
        raise ProfileExtractionError(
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
        raise ProfileExtractionError(
            "profile anchor count diverged during deterministic link extraction"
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


def _meaningful_document_title(soup: BeautifulSoup) -> str | None:
    if soup.title is None:
        return None
    value = _normalize_text(soup.title.get_text(" ", strip=True))
    if not value:
        return None
    if value.casefold() in _BOILERPLATE_TITLES:
        return None
    return value


def _derive_title_and_review(
    soup: BeautifulSoup,
) -> tuple[str, list[str]]:
    lbl_node = soup.find(id="lblname")
    lbl_name: str | None = None
    if isinstance(lbl_node, Tag):
        text = _normalize_text(lbl_node.get_text(" ", strip=True))
        if text:
            lbl_name = text

    doc_title = _meaningful_document_title(soup)

    if lbl_name and doc_title and lbl_name != doc_title:
        return lbl_name, ["profile-name-title-mismatch"]

    if lbl_name:
        return lbl_name, []

    if doc_title:
        return doc_title, []

    raise ProfileExtractionError(
        "Profile title could not be derived from #lblname or document title"
    )


def _stable_identity(source_url: str) -> tuple[str, str]:
    digest = hashlib.sha256(source_url.encode("utf-8")).hexdigest()
    return f"person-{digest}", f"person-{digest[:16]}"


def _extract_structured_fields(
    soup: BeautifulSoup, *, source_url: str
) -> dict[str, object]:
    fields: dict[str, object] = {}

    desig_el = soup.find(id="lbldesignation")
    if isinstance(desig_el, Tag):
        norm_desig = _normalize_text(desig_el.get_text(" ", strip=True))
        if norm_desig:
            fields["designation"] = norm_desig

    joining_el = soup.find(id="lbljoining")
    if isinstance(joining_el, Tag):
        raw_joining = _normalize_text(joining_el.get_text(" ", strip=True))
        cleaned_date = re.sub(
            r"(?i)^joined\s+institute\s+on\s*:\s*", "", raw_joining
        ).strip()
        if cleaned_date:
            fields["joinedDate"] = cleaned_date

    qual_el = soup.find(id="lblqualification")
    if isinstance(qual_el, Tag):
        norm_qual = _normalize_text(qual_el.get_text(" ", strip=True))
        if norm_qual:
            fields["qualifications"] = norm_qual

    email_el = soup.find(id="lblemailid")
    if isinstance(email_el, Tag):
        raw_email = _normalize_text(email_el.get_text(" ", strip=True))
        if raw_email and raw_email != "-":
            tokens = [t.strip() for t in re.split(r"[,;]", raw_email) if t.strip()]
            seen_emails: set[str] = set()
            emails: list[str] = []
            for token in tokens:
                if token and token != "-" and token not in seen_emails:
                    seen_emails.add(token)
                    emails.append(token)
            if emails:
                fields["emailAddresses"] = emails

    phone_numbers: list[str] = []
    seen_phones: set[str] = set()
    for phone_id in ("lblPhoneOff", "lblPhoneRes"):
        phone_el = soup.find(id=phone_id)
        if isinstance(phone_el, Tag):
            norm_phone = _normalize_text(phone_el.get_text(" ", strip=True))
            if norm_phone and norm_phone != "-" and norm_phone not in seen_phones:
                seen_phones.add(norm_phone)
                phone_numbers.append(norm_phone)
    if phone_numbers:
        fields["phoneNumbers"] = phone_numbers

    img_el = soup.find(id="imgFaculty")
    if isinstance(img_el, Tag):
        src = img_el.get("src")
        if src is not None:
            raw_src = (
                " ".join(str(s) for s in src) if isinstance(src, list) else str(src)
            )
            raw_src = raw_src.strip()
            if raw_src and not _is_dangerous_url_attribute(raw_src):
                resolved = urljoin(source_url, raw_src)
                parsed_img = urlsplit(resolved)
                if parsed_img.scheme in {"http", "https"}:
                    fields["profileImageUrl"] = resolved

    add_el = soup.find(id="lblAddP")
    if isinstance(add_el, Tag):
        norm_add = _normalize_text(add_el.get_text(" ", strip=True))
        if norm_add and norm_add != "-":
            fields["officeAddress"] = norm_add

    we_el = soup.find(id="PanelWE")
    if isinstance(we_el, Tag):
        cb = we_el.select_one(".card-body")
        target_el = cb if isinstance(cb, Tag) else we_el
        norm_we = _normalize_text(target_el.get_text(" ", strip=True))
        cleaned_we = re.sub(
            r"^\s*work\s+experience\s*", "", norm_we, flags=re.IGNORECASE
        ).strip()
        if cleaned_we:
            fields["workExperience"] = cleaned_we

    res_el = soup.find(id="PanelReasearch")
    if isinstance(res_el, Tag):
        cb = res_el.select_one(".card-body")
        target_el = cb if isinstance(cb, Tag) else res_el
        norm_res = _normalize_text(target_el.get_text(" ", strip=True))
        cleaned_res = re.sub(
            r"^\s*research\s+areas\s*", "", norm_res, flags=re.IGNORECASE
        ).strip()
        if cleaned_res:
            fields["researchAreas"] = [cleaned_res]

    return fields


class ProfileExtractor(BaseExtractor):
    """Offline Person profile extractor using reviewed Gate-3 source patterns."""

    @property
    def extractor_id(self) -> str:
        return "profile"

    @property
    def extractor_version(self) -> str:
        return "1.0.0"

    @property
    def entity_type(self) -> EntityType:
        return EntityType.PERSON

    def extract(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> ExtractionResult:
        _verify_source_hash(source)
        _validate_route(source)

        soup = BeautifulSoup(source.raw_html, "lxml")

        panel = soup.select_one(_BODY_SELECTOR)
        if not isinstance(panel, Tag):
            raise ProfileExtractionError(
                "Profile body container (.stylepanel) not found in HTML snapshot"
            )

        sanitized_node, body_html, _ = _sanitize_node(panel)
        source_links = _extract_source_links(
            sanitized_node, source_url=source.source_url
        )

        title, review_reasons = _derive_title_and_review(soup)

        if review_reasons:
            confidence = ExtractionConfidence.MEDIUM
            review_state = ExtractionReviewState.REVIEW_REQUIRED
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
        }

        structured = _extract_structured_fields(soup, source_url=source.source_url)
        entity.update(structured)

        return ExtractionResult(
            entity_type=self.entity_type,
            entity=entity,
            confidence=confidence,
            review_state=review_state,
            review_reasons=tuple(review_reasons),
        )


__all__ = ["ProfileExtractor"]

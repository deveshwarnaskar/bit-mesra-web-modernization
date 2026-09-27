"""Shared internal helper utilities for CRAWL-024 extractors."""

from __future__ import annotations

import copy
import hashlib
import re
from typing import Any
from urllib.parse import urlparse

from bs4 import Tag

from bit_crawler.classification.classifier import classify_url
from bit_crawler.classification.models import UrlClassification
from bit_crawler.extractors.models import ExtractionSource
from bit_crawler.links.extractor import extract_links

_ACTIVE_TAGS = ("script", "style", "noscript", "template")
_URL_ATTRIBUTES = {"href", "src", "action", "data", "formaction"}


def verify_source_hash(source: ExtractionSource, error_cls: type[Exception]) -> None:
    """Verify source_sha256 matches raw_html sha256 case-insensitively."""
    expected_hash = source.source_sha256.lower()
    actual_hash = hashlib.sha256(source.raw_html).hexdigest().lower()
    if actual_hash != expected_hash:
        raise error_cls(
            f"Source SHA-256 mismatch: expected {expected_hash}, got {actual_hash}"
        )


def validate_route(
    source: ExtractionSource,
    *,
    expected_family: str,
    path_pattern: str,
    error_cls: type[Exception],
) -> None:
    """Validate source route_family and path against exact route boundaries."""
    if source.route_family is not None and source.route_family != expected_family:
        raise error_cls(
            f"Route family mismatch: expected {expected_family!r}, "
            f"got {source.route_family!r}"
        )

    path = urlparse(source.source_url).path
    if not re.match(path_pattern, path):
        raise error_cls(
            f"Path mismatch for {expected_family}: {path!r} "
            f"does not match pattern {path_pattern!r}"
        )


def normalize_text(text: str) -> str:
    """Normalize whitespace in text content."""
    return " ".join(text.split())


def is_dangerous_url_attribute(val: Any) -> bool:
    """Check if attribute value contains dangerous scheme prefix."""
    if isinstance(val, list):
        s_val = " ".join(str(v) for v in val).strip().lower()
    else:
        s_val = str(val).strip().lower()
    return s_val.startswith(
        ("javascript:", "vbscript:", "data:text/html", "data:text/javascript")
    )


def sanitize_node(source_node: Tag) -> Tag:
    """Deep-copy and sanitize a BeautifulSoup Tag in place."""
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
            if lowered in _URL_ATTRIBUTES and is_dangerous_url_attribute(
                element.attrs[attribute]
            ):
                del element.attrs[attribute]
    return node


def classify_source_link_kind(destination: str) -> str:
    """Classify resolved link target URL."""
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


def extract_node_source_links(node: Tag, *, source_url: str) -> list[dict[str, str]]:
    """Extract sourceLinks only from anchors inside node in DOM order."""
    anchors = [a for a in node.find_all("a") if a.has_attr("href")]
    if not anchors:
        return []

    extracted = extract_links(str(node), source_url=source_url)
    result: list[dict[str, str]] = []
    for anchor, link in zip(anchors, extracted, strict=False):
        item: dict[str, str] = {
            "url": link.resolved_destination,
            "kind": classify_source_link_kind(link.resolved_destination),
        }
        if link.anchor_text:
            item["text"] = link.anchor_text

        title_value = anchor.get("title")
        if title_value is not None:
            if isinstance(title_value, list):
                title = normalize_text(" ".join(str(v) for v in title_value))
            else:
                title = normalize_text(str(title_value))
            if title:
                item["title"] = title

        result.append(item)
    return result

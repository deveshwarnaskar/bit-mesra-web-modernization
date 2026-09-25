"""Deterministic offline HTML link extractor (CRAWL-011).

Extracts anchor links from HTML markup in document order, preserving raw href
attribute values and resolving relative destinations against document base URL.

Pure, deterministic, and completely offline.
Zero network access, zero database persistence, zero JavaScript execution.
"""

from __future__ import annotations

from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from bit_crawler.links.errors import InvalidSourceUrlError
from bit_crawler.links.models import ExtractedLink

SUPPORTED_SOURCE_SCHEMES = frozenset({"http", "https"})


def validate_source_url(source_url: str) -> str:
    """Validate a source URL without silently repairing or normalizing it.

    Requires an absolute HTTP/HTTPS URL with a parsed hostname and valid port.
    Leading/trailing whitespace and malformed authorities are rejected.
    """
    if not isinstance(source_url, str) or not source_url:
        raise InvalidSourceUrlError("source_url must be a non-empty string.")
    if source_url != source_url.strip():
        raise InvalidSourceUrlError(
            "source_url must not contain leading or trailing whitespace."
        )

    try:
        parts = urlsplit(source_url)
        hostname = parts.hostname
        _ = parts.port
    except ValueError as exc:
        raise InvalidSourceUrlError("source_url is malformed.") from exc

    if parts.scheme.lower() not in SUPPORTED_SOURCE_SCHEMES:
        raise InvalidSourceUrlError(
            f"Unsupported source URL scheme '{parts.scheme}'. "
            "Only HTTP and HTTPS are supported."
        )
    if not hostname:
        raise InvalidSourceUrlError("source_url lacks a valid hostname.")

    return source_url


def extract_links(
    html: bytes | str,
    *,
    source_url: str,
) -> tuple[ExtractedLink, ...]:
    """Extract all anchor links from HTML markup in document order.

    Parameters
    ----------
    html:
        Raw HTML source evidence as bytes or string.
    source_url:
        The absolute HTTP/HTTPS URL of the document where the HTML was fetched.

    Returns
    -------
    tuple[ExtractedLink, ...]
        Immutable tuple of extracted links in exact document order without
        deduplication.
    """
    validated_source = validate_source_url(source_url)

    if not isinstance(html, (bytes, str)):
        raise TypeError(f"html must be bytes or str, got {type(html).__name__}")

    soup = BeautifulSoup(html, "lxml")

    # Determine effective document base URL from the first <base href="..."> if present
    effective_base = validated_source
    base_tag = soup.find("base", href=True)
    if base_tag is not None:
        raw_base_href = base_tag.get("href")
        if (
            raw_base_href is not None
            and isinstance(raw_base_href, str)
            and raw_base_href.strip()
        ):
            # Resolve relative base href against source_url
            effective_base = urljoin(validated_source, raw_base_href.strip())

    links: list[ExtractedLink] = []

    for tag in soup.find_all("a"):
        # Anchors without href attribute are not link destinations and are skipped
        if not tag.has_attr("href"):
            continue

        raw_href_val = tag["href"]
        if isinstance(raw_href_val, list):
            raw_href = " ".join(str(item) for item in raw_href_val)
        else:
            raw_href = str(raw_href_val)

        # Resolve destination against effective base URL
        resolved_destination = urljoin(effective_base, raw_href)

        # Deterministic human-readable anchor text with normalized whitespace
        raw_text = tag.get_text(" ")
        anchor_text = " ".join(raw_text.split())

        # Preserve parsed rel token spelling and document order as evidence.
        rel_val = tag.get("rel")
        if rel_val is None:
            rel_tuple: tuple[str, ...] = ()
        elif isinstance(rel_val, list):
            rel_tuple = tuple(str(x).strip() for x in rel_val if str(x).strip())
        elif isinstance(rel_val, str):
            rel_tuple = tuple(x for x in rel_val.split() if x)
        else:
            rel_tuple = ()

        # Target attribute
        target_val = tag.get("target")
        target = str(target_val) if target_val is not None else None

        links.append(
            ExtractedLink(
                source_url=validated_source,
                raw_href=raw_href,
                resolved_destination=resolved_destination,
                anchor_text=anchor_text,
                rel=rel_tuple,
                target=target,
            )
        )

    return tuple(links)

"""Deterministic offline sitemap XML parser (CRAWL-005).

The parser accepts sitemap XML content or bytes supplied by the caller. It
never downloads a sitemap, never resolves external entities or schemas, never
fetches a DTD, and never performs network I/O. It supports ordinary ``urlset``
documents and ``sitemapindex`` documents; any other root element is rejected
with a deterministic document warning. A ``sitemapindex`` is parsed as a list
of child sitemap references only -- fetching or recursively parsing those child
sitemaps is out of scope for this ticket.

Source evidence is preserved verbatim: ``raw_loc``, ``raw_lastmod``, and the
exact source order of records are kept, duplicates are never deduplicated, and
URL normalization from CRAWL-004 is attached only as an explicit derived result.
"""

from __future__ import annotations

import re
from datetime import date
from xml.etree.ElementTree import ParseError, fromstring

from bit_crawler.normalization import UrlNormalizationResult, normalize_url
from bit_crawler.sitemap.models import (
    SitemapDocumentType,
    SitemapIndexRecord,
    SitemapParseResult,
    SitemapUrlRecord,
)

_LASTMOD_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_LASTMOD_DATETIME_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(Z|[+-]\d{2}:\d{2})$"
)


def _as_string(content: str | bytes) -> str | None:
    """Decode sitemap input as UTF-8.

    Sitemap protocol input is UTF-8. Invalid UTF-8 bytes never escape as an
    uncaught ``UnicodeDecodeError``; they flow into the result model as a
    deterministic ``invalid_utf8`` document warning instead of being silently
    replaced.
    """
    if isinstance(content, bytes):
        try:
            return content.decode("utf-8")
        except UnicodeDecodeError:
            return None
    return content


def _local_tag(tag: str) -> str:
    """Return the element local name, ignoring any XML namespace prefix.

    ElementTree represents namespaced tags as ``{namespace}local``. Matching on
    the local name alone supports the standard sitemap namespace and equivalent
    documents without depending on a fragile prefix.
    """
    return tag.rsplit("}", 1)[-1]


def _detect_doctype(content: str) -> bool:
    """True when a ``<!DOCTYPE`` declaration is present anywhere.

    The sitemap specification does not use a DTD, and the parser offers no
    schema. Treating any DOCTYPE as an unsupported document is a conservative
    default that also blocks external-entity expansion at the source.
    """
    return "<!DOCTYPE" in content.upper()


def _validate_lastmod(raw: str) -> tuple[str, ...]:
    """Validate a raw ``lastmod`` value against the sitemap W3C datetime profile.

    Only the stripped value is validated; the raw text itself is preserved
    untouched on the record. Missing/empty values are not an error.

    Accepted forms (from the sitemaps.org W3C _Datetime_ profile):

    * ``YYYY-MM-DD`` (complete date)
    * ``YYYY-MM-DDTHH:MM:SSZ`` (UTC)
    * ``YYYY-MM-DDTHH:MM:SS+HH:MM`` and ``-HH:MM`` (offset)
    * fractional seconds after ``SS`` (e.g. ``.123``)

    Overly-permissive ISO forms that are NOT the intended sitemap profile --
    such as ``20260922`` (basic format), ``2026-W39-2`` (week date), or a
    timestamp without seconds and timezone such as ``2026-09-22T10:30`` --
    are rejected with the ``invalid_lastmod`` warning. Calendar and clock
    validity are enforced too, so ``2026-13-40`` or ``24:99:99`` never pass.
    """
    stripped = raw.strip()
    if stripped == "":
        return ()
    match = _LASTMOD_DATE_RE.fullmatch(stripped)
    if match is not None:
        year, month, day = (int(part) for part in match.groups())
        if _valid_ymd(year, month, day):
            return ()
        return ("invalid_lastmod",)
    match = _LASTMOD_DATETIME_RE.fullmatch(stripped)
    if match is not None:
        date_part, hh, mm, ss, zone = match.groups()
        year, month, day = (int(part) for part in date_part.split("-"))
        if not _valid_ymd(year, month, day):
            return ("invalid_lastmod",)
        if not (0 <= int(hh) <= 23 and 0 <= int(mm) <= 59 and 0 <= int(ss) <= 59):
            return ("invalid_lastmod",)
        if not _valid_zone(zone):
            return ("invalid_lastmod",)
        return ()
    return ("invalid_lastmod",)


def _valid_ymd(year: int, month: int, day: int) -> bool:
    try:
        date(year, month, day)
        return True
    except ValueError:
        return False


def _valid_zone(zone: str) -> bool:
    """Validate the UTC designator or numeric offset of a W3C datetime.

    ``Z`` is valid on its own; an offset must be ``+HH:MM`` or ``-HH:MM`` with
    ``0 <= HH <= 23`` and ``0 <= MM <= 59`` (deterministic W3C-compatible
    bounds; the unusual ``+14:00``-style maximums are not needed by this
    sitemap profile).
    """
    if zone == "Z":
        return True
    sign = zone[0]
    if sign not in "+-":
        return False
    oh, om = (int(part) for part in zone[1:].split(":"))
    return 0 <= oh <= 23 and 0 <= om <= 59


def _extract_children(element) -> dict[str, str]:
    """Collect first-occurrence text for ``loc`` and ``lastmod`` children.

    Local element names are matched so any prefix/document namespace works.
    ``lastmod`` presence is tracked distinctly: a missing element yields
    ``None``, a present-but-empty element yields ``""``.
    """
    found: dict[str, str | None] = {"loc": None, "lastmod": None}
    for child in element:
        local = _local_tag(child.tag)
        if local in found and found[local] is None:
            found[local] = child.text or ""
    return found  # type: ignore[return-value]


def _build_record(
    index: int,
    raw_loc: str | None,
    raw_lastmod_raw: str | None,
) -> tuple[str, str | None, tuple[str, ...], UrlNormalizationResult, bool]:
    """Return evidence fields plus a derived normalization and review flag.

    ``raw_loc`` (``None`` when no ``loc`` element exists, ``""`` when the
    element is blank) is preserved verbatim on the record; the normalization
    result is a separate derived value and never replaces it.
    """
    loc = raw_loc if raw_loc is not None else ""
    normalization: UrlNormalizationResult = normalize_url(loc)
    warnings: list[str] = []
    if raw_loc is None:
        warnings.append("missing_loc")
    elif loc.strip() == "":
        warnings.append("blank_loc")
    lastmod_raw = raw_lastmod_raw
    if lastmod_raw is not None:
        lastmod_warnings = _validate_lastmod(lastmod_raw)
        warnings.extend(lastmod_warnings)
    review_required = bool(normalization.review_required or warnings)
    return loc, lastmod_raw, tuple(warnings), normalization, review_required


def _parse_urlset(root) -> tuple[tuple[SitemapUrlRecord, ...], ...]:
    records: list[SitemapUrlRecord] = []
    index = 0
    for element in root:
        if _local_tag(element.tag) != "url":
            continue
        children = _extract_children(element)
        (
            loc,
            lastmod_raw,
            warnings,
            normalization,
            review_required,
        ) = _build_record(index, children["loc"], children["lastmod"])
        records.append(
            SitemapUrlRecord(
                record_index=index,
                raw_loc=loc,
                raw_lastmod=lastmod_raw,
                normalization=normalization,
                review_required=review_required,
                warnings=warnings,
            )
        )
        index += 1
    return (tuple(records),)


def _parse_sitemapindex(root) -> tuple[tuple[SitemapIndexRecord, ...], ...]:
    records: list[SitemapIndexRecord] = []
    index = 0
    for element in root:
        if _local_tag(element.tag) != "sitemap":
            continue
        children = _extract_children(element)
        (
            loc,
            lastmod_raw,
            warnings,
            normalization,
            review_required,
        ) = _build_record(index, children["loc"], children["lastmod"])
        records.append(
            SitemapIndexRecord(
                record_index=index,
                raw_loc=loc,
                raw_lastmod=lastmod_raw,
                normalization=normalization,
                review_required=review_required,
                warnings=warnings,
            )
        )
        index += 1
    return (tuple(records),)


def parse_sitemap(content: str | bytes) -> SitemapParseResult:
    """Parse sitemap XML content into an immutable, deterministic result.

    ``content`` is supplied by the caller; this function never downloads it.
    Both ordinary ``urlset`` documents and ``sitemapindex`` documents are
    supported. Namespace handling matches local element names, so no specific
    XML prefix is ever required. Invalid UTF-8 byte input is reported as a
    deterministic ``invalid_utf8`` document warning, never as a raised
    exception, and invalid bytes are never silently replaced.
    """
    text = _as_string(content)
    if text is None:
        return SitemapParseResult(
            document_type=SitemapDocumentType.UNSUPPORTED,
            document_warnings=("invalid_utf8",),
        )
    if _detect_doctype(text):
        return SitemapParseResult(
            document_type=SitemapDocumentType.UNSUPPORTED,
            document_warnings=("doctype_declared",),
        )
    try:
        root = fromstring(text)
    except ParseError:
        return SitemapParseResult(
            document_type=SitemapDocumentType.UNSUPPORTED,
            document_warnings=("malformed_xml",),
        )

    local = _local_tag(root.tag)
    if local == "urlset":
        (url_records,) = _parse_urlset(root)
        return SitemapParseResult(
            document_type=SitemapDocumentType.URLSET,
            url_records=url_records,
        )
    if local == "sitemapindex":
        (index_records,) = _parse_sitemapindex(root)
        return SitemapParseResult(
            document_type=SitemapDocumentType.SITEMAPINDEX,
            index_records=index_records,
        )
    return SitemapParseResult(
        document_type=SitemapDocumentType.UNSUPPORTED,
        document_warnings=("unsupported_root",),
    )


__all__ = ["parse_sitemap"]

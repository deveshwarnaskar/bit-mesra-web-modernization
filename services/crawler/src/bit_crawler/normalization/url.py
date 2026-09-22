"""Conservative HTTP(S) URL identity normalization (CRAWL-004).

This module implements a single pure function, ``normalize_url``, that turns a
raw caller-supplied URL into a canonical identity *only when one can be safely
derived*. The raw spelling is never mutated; it is always preserved verbatim on
the result.

Why this is conservative
------------------------
The BIT Mesra source site mixes route generations and casing (``/Show_profile/``
versus ``/show_profile/``), relies on query parameters such as
``cid``/``pid``/``deptid``, and contains malformed legacy URLs. Repairing those
silently would corrupt source evidence. This module therefore:

* lowercases only the scheme and hostname (identity-safe),
* maps the documented ``www.bitmesra.ac.in`` alias to ``bitmesra.ac.in``,
* removes the URL fragment,
* removes only default ports (an explicit empty port delimiter is preserved),
* upper-cases hex digits inside valid percent triplets everywhere including
  the host, without ever decoding them, and
* permits only the ``http``/``https`` scheme.

It never decodes percent-encoding, never lowercases paths, never collapses
repeated slashes or dot segments, never reorders query parameters, never
rebuilds query strings, and never silently erases empty port delimiters.
Malformed, ambiguous, or review-required input is reported through
``UrlNormalizationResult`` instead of being repaired.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlsplit

SUPPORTED_SCHEMES = {"http", "https"}
HOST_ALIASES = {"www.bitmesra.ac.in": "bitmesra.ac.in"}
DEFAULT_PORTS = {"http": 80, "https": 443}

_HEX = frozenset("0123456789abcdefABCDEF")
_ASCII_CONTROL_CHARS = frozenset(chr(code) for code in range(0x20)) | {"\x7f"}


@dataclass(frozen=True)
class UrlNormalizationResult:
    """Outcome of a single conservative normalization pass.

    ``raw_url`` is always the exact caller-supplied string.

    ``normalized_url`` is the canonical HTTP(S) identity when one is safely
    derivable, otherwise ``None``.

    ``review_required`` is ``True`` for any malformed, suspicious, ambiguous,
    or human-confirmation-required input, and ``False`` only for URLs that were
    safely normalized.

    ``warnings`` is a deterministic tuple of machine-readable codes.

    ``suggested_repair`` is set only when a mechanically obvious repair exists;
    it is never used as truth and never substitutes for the raw URL.
    """

    raw_url: str
    normalized_url: str | None
    review_required: bool
    warnings: tuple[str, ...]
    suggested_repair: str | None = None


def _flag(raw_url: str, warning: str) -> UrlNormalizationResult:
    return UrlNormalizationResult(
        raw_url=raw_url,
        normalized_url=None,
        review_required=True,
        warnings=(warning,),
    )


def _valid_triplet(text: str, index: int) -> bool:
    if index + 2 >= len(text):
        return False
    first = text[index + 1]
    second = text[index + 2]
    return first in _HEX and second in _HEX


def _contains_invalid_percent(text: str) -> bool:
    """Return True when a ``%`` is not followed by two hex digits."""
    for index, char in enumerate(text):
        if char == "%" and not _valid_triplet(text, index):
            return True
    return False


def _uppercase_percent_hex(text: str) -> str:
    """Uppercase hex digits inside valid percent triplets, nothing else.

    ``%7e`` becomes ``%7E``; ``%2F`` is untouched; no byte is decoded.
    """
    rebuild: list[str] = []
    index = 0
    while index < len(text):
        char = text[index]
        if char == "%" and _valid_triplet(text, index):
            rebuild.append("%" + text[index + 1 : index + 3].upper())
            index += 3
            continue
        rebuild.append(char)
        index += 1
    return "".join(rebuild)


def _has_explicit_query_delimiter(raw_url: str) -> bool:
    """True when the raw text contains an explicit ``?`` before any ``#``.

    ``https://example.org/path?`` carries an empty query component that
    ``urlsplit`` renders as ``query == ""``, indistinguishable from no query.
    Scanning the original text is the only way to preserve that delimiter.
    A ``?`` occurring after a ``#`` lives inside the fragment and is dropped
    with it.
    """
    found_query = raw_url.find("?")
    found_fragment = raw_url.find("#")
    if found_query == -1:
        return False
    if found_fragment == -1:
        return True
    return found_query < found_fragment


def _lowercase_host(host: str) -> str:
    lowered = host.lower()
    if lowered in HOST_ALIASES:
        return HOST_ALIASES[lowered]
    return lowered


def _canonical_host(parts: object) -> str:
    """Canonical host: lowercase, alias-mapped, percent-triplet hex uppercased.

    Percent-encoding is never decoded here; only the hex letters inside valid
    triplets are uppercased, consistent with path/query handling.
    """
    host = _lowercase_host(parts.hostname)
    return _uppercase_percent_hex(host)


def _scheme_warning(raw_url: str, scheme: str) -> str:
    if scheme == "":
        # ``//bitmesra.ac.in/foo`` is an absolute URL with its scheme dropped;
        # ``/relative`` or ``bitmesra.ac.in/foo`` is a relative reference.
        if raw_url.startswith("//"):
            return "missing_scheme"
        return "relative_url"
    return "unsupported_scheme"


def _rebuild_url(parts: object, raw_url: str) -> str:
    """Rebuild the canonical identity from split components.

    ``parts`` is a ``urllib.parse.SplitResult``. Host lowercasing, alias
    mapping, fragment removal, default-port removal, and percent-triplet hex
    casing are applied; path and query are preserved byte-for-byte except for
    percent-triplet hex casing. An explicit empty port delimiter is preserved.
    """
    scheme = parts.scheme.lower()
    host = _canonical_host(parts)
    port = parts.port
    default_port = DEFAULT_PORTS[scheme]
    empty_port_delimiter = parts.netloc.endswith(":")

    if ":" in host:
        authority = f"[{host}]"
    else:
        authority = host
    if empty_port_delimiter:
        authority = f"{authority}:"
    elif port is not None and port != default_port:
        authority = f"{authority}:{port}"

    path = _uppercase_percent_hex(parts.path)
    query = _uppercase_percent_hex(parts.query)

    rebuilt = f"{scheme}://{authority}{path}"
    if query or _has_explicit_query_delimiter(raw_url):
        rebuilt += "?" + query
    return rebuilt


def normalize_url(raw_url: str) -> UrlNormalizationResult:
    """Normalize a raw URL into a canonical HTTP(S) identity.

    The raw string is never modified. The function is deterministic and pure;
    it performs no I/O, no network access, and uses only the standard library.
    """
    if raw_url == "":
        return _flag(raw_url, "empty_url")

    if any(char in _ASCII_CONTROL_CHARS for char in raw_url):
        return _flag(raw_url, "control_characters")

    stripped = raw_url.strip()
    if stripped == "":
        return _flag(raw_url, "whitespace_only_url")

    if " " in stripped:
        # A literal ASCII space anywhere in the trimmed URL is never a safe
        # identity; we do not percent-encode it silently.
        return _flag(raw_url, "space_character")

    if stripped != raw_url:
        # Removing outer whitespace is mechanically obvious, but we never
        # silently substitute the repair: the value stays unreviewed and the
        # identity is left to human confirmation.
        inner = normalize_url(stripped)
        suggested = inner.normalized_url
        return UrlNormalizationResult(
            raw_url=raw_url,
            normalized_url=None,
            review_required=True,
            warnings=("outer_whitespace",),
            suggested_repair=suggested,
        )

    if _contains_invalid_percent(raw_url):
        return _flag(raw_url, "invalid_percent_escape")

    try:
        parts = urlsplit(raw_url)
    except ValueError:
        # Malformed authority/netloc shapes (e.g. unclosed IPv6 brackets)
        # surface here from urllib itself, distinct from an invalid port.
        return _flag(raw_url, "invalid_authority")

    try:
        _ = parts.port  # raises ValueError on invalid ports
    except ValueError:
        return _flag(raw_url, "invalid_port")

    try:
        hostname = parts.hostname
    except ValueError:
        return _flag(raw_url, "invalid_authority")

    if parts.scheme not in SUPPORTED_SCHEMES:
        return _flag(raw_url, _scheme_warning(raw_url, parts.scheme))

    if hostname is None or hostname == "":
        return _flag(raw_url, "missing_hostname")

    if parts.username is not None or parts.password is not None:
        # Never echo credentials; a secret-bearing URL is never a registry
        # identity and always requires review.
        return _flag(raw_url, "userinfo_present")

    if re.search(r"(?i)https?://", parts.path):
        # e.g. ``https://bitmesra.ac.in/foohttps://bitmesra.ac.in/bar``
        # is ONE string, never split and never auto-repaired.
        return _flag(raw_url, "embedded_absolute_url")

    return UrlNormalizationResult(
        raw_url=raw_url,
        normalized_url=_rebuild_url(parts, raw_url),
        review_required=False,
        warnings=(),
    )


__all__ = [
    "UrlNormalizationResult",
    "normalize_url",
]

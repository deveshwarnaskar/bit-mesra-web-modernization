"""Validation helpers and typed errors for the URL registry (CRAWL-003).

This module performs structural URL suitability checks only. It is deliberately
NOT a URL normalizer: www-alias handling, default-port removal, percent
encoding normalization, fragment stripping, and query normalization belong to
CRAWL-004.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit

_VALID_SCHEMES = {"http", "https"}


class RegistryError(Exception):
    """Base error for the URL registry."""


class RegistryValidationError(RegistryError):
    """Input to the registry failed structural validation."""


class RegistryNotFoundError(RegistryError):
    """A requested registry record does not exist."""


def serialize_config_deterministic(config: Mapping[str, Any]) -> str:
    """Serialize a crawl-run configuration to deterministic canonical JSON.

    Keys are sorted, separators are compact, non-ASCII characters are kept,
    and ``repr()`` is never used. Raises :class:`RegistryValidationError` for
    invalid or non-JSON-serializable configuration.
    """
    try:
        return json.dumps(
            config,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
    except (TypeError, ValueError) as exc:
        raise RegistryValidationError(
            f"crawl-run configuration is not JSON-serializable: {exc}"
        ) from exc


@dataclass(frozen=True)
class ParsedUrlParts:
    """Structurally extracted components used to populate a ``urls`` row."""

    scheme: str
    host: str
    path: str
    query: str


def _require_non_empty(value: str, field: str) -> None:
    if not value or not value.strip():
        raise RegistryValidationError(f"{field} must not be empty")


def _validate_normalized_url(normalized_url: str) -> None:
    """Structurally validate a caller-selected normalized URL identity."""
    _require_non_empty(normalized_url, "normalized_url")

    split = urlsplit(normalized_url)
    if split.scheme not in _VALID_SCHEMES:
        raise RegistryValidationError(
            f"normalized_url scheme must be http or https; got {split.scheme!r}"
        )
    if not split.hostname:
        raise RegistryValidationError("normalized_url must include a hostname")
    if split.username is not None or split.password is not None:
        raise RegistryValidationError(
            "normalized_url must not contain embedded userinfo/credentials"
        )
    if split.fragment:
        raise RegistryValidationError(
            "normalized_url must not contain a fragment; "
            "fragment removal belongs to URL normalization (CRAWL-004)"
        )


def struct_validate_url_parts(raw_url: str, normalized_url: str) -> ParsedUrlParts:
    """Validate structural suitability of a URL registration.

    The ``normalized_url`` is treated as the caller-selected identity; the
    ``raw_url`` is the first observed spelling and only needs to be non-empty.
    Raises :class:`RegistryValidationError` with a specific message per failure
    mode. Returns the parsed storage components; the path is stored as ``/``
    when empty and the query is preserved exactly as provided.
    """
    _require_non_empty(raw_url, "raw_url")
    _validate_normalized_url(normalized_url)

    split = urlsplit(normalized_url)
    return ParsedUrlParts(
        scheme=split.scheme,
        host=split.hostname or "",
        path=split.path if split.path else "/",
        query=split.query,
    )


def canonical_utc_iso(value: datetime) -> str:
    """Validate and normalize a timezone-aware datetime to canonical UTC text.

    Naive datetimes are rejected with :class:`RegistryValidationError`; aware
    datetimes are shifted to UTC and rendered as canonical ISO-8601 text
    (``YYYY-MM-DDTHH:MM:SS.ffffff+00:00``), the single persisted timestamp form.
    """
    if value.tzinfo is None or value.utcoffset() is None:
        raise RegistryValidationError(
            "timestamp must be timezone-aware; naive datetimes are rejected"
        )
    return value.astimezone(UTC).isoformat()


def resolve_timestamp(value: datetime | None) -> str:
    """Return canonical UTC ISO-8601 text for a supplied or current instant.

    ``None`` resolves to ``datetime.now(UTC)``; supplied values are validated
    by :func:`canonical_utc_iso`.
    """
    if value is None:
        return datetime.now(UTC).isoformat()
    return canonical_utc_iso(value)


def parse_utc_iso(text: str) -> datetime:
    """Parse canonical UTC ISO-8601 text back into a timezone-aware datetime."""
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise RegistryValidationError(
            f"stored timestamp is not timezone-aware: {text!r}"
        )
    return parsed


__all__ = [
    "ParsedUrlParts",
    "RegistryError",
    "RegistryNotFoundError",
    "RegistryValidationError",
    "canonical_utc_iso",
    "parse_utc_iso",
    "resolve_timestamp",
    "serialize_config_deterministic",
    "struct_validate_url_parts",
]

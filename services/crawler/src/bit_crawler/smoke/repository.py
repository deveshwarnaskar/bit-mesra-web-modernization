"""Focused persistence repository for crawler fetch observations (CRAWL-016).

Updates HTTP response metadata on existing `urls` records without modifying
crawl state (which is owned strictly by `CrawlScheduler`) or immutable URL identities.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from bit_crawler.registry.models import UrlRecord
from bit_crawler.registry.repository import RegistryRepository
from bit_crawler.registry.validation import (
    RegistryValidationError,
)

_UNSET: Any = object()


def _validate_positive_int(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise RegistryValidationError(f"{field} must be a positive integer")
    return value


class SmokeObservationRepository:
    """Typed observation persistence helper for existing `urls` rows."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise RegistryValidationError(
                f"Expected sqlite3.Connection, got {type(connection).__name__}"
            )
        self._connection = connection
        self._registry = RegistryRepository(connection)

    def get_url(self, url_id: int) -> UrlRecord:
        """Fetch URL record by integer id."""
        return self._registry.get_url(url_id)

    def update_observation(
        self,
        url_id: int,
        *,
        http_status: int | None | object = _UNSET,
        content_type: str | None | object = _UNSET,
        final_url: str | None | object = _UNSET,
        content_hash: str | None | object = _UNSET,
        error_code: str | None | object = _UNSET,
        error_detail: str | None | object = _UNSET,
    ) -> UrlRecord:
        """Update an existing URL row's HTTP response observations.

        Parameters
        ----------
        url_id:
            Positive integer ID of the existing URL row.
        http_status:
            Observed HTTP status code, or None to clear.
        content_type:
            Observed Content-Type header, or None to clear.
        final_url:
            Observed final response URL after any server resolution, or None to clear.
        content_hash:
            SHA-256 hash of stored HTML snapshot, or None to clear.
        error_code:
            Sanitized error classification code, or None to clear.
        error_detail:
            Sanitized error explanation string, or None to clear.

        Returns
        -------
        UrlRecord
            Updated typed URL record.

        Raises
        ------
        RegistryValidationError:
            If url_id is non-positive or types are invalid.
        RegistryNotFoundError:
            If url_id does not exist in the database.
        """
        validated_id = _validate_positive_int(url_id, "url_id")

        # Verify URL exists before updating
        self.get_url(validated_id)

        updates: list[str] = []
        params: list[Any] = []

        if http_status is not _UNSET:
            if http_status is not None and (
                isinstance(http_status, bool) or not isinstance(http_status, int)
            ):
                raise RegistryValidationError(
                    "http_status must be an integer, None, or omitted"
                )
            updates.append("http_status = ?")
            params.append(http_status)

        if content_type is not _UNSET:
            if content_type is not None and not isinstance(content_type, str):
                raise RegistryValidationError(
                    "content_type must be a string, None, or omitted"
                )
            updates.append("content_type = ?")
            params.append(content_type)

        if final_url is not _UNSET:
            if final_url is not None and not isinstance(final_url, str):
                raise RegistryValidationError(
                    "final_url must be a string, None, or omitted"
                )
            updates.append("final_url = ?")
            params.append(final_url)

        if content_hash is not _UNSET:
            if content_hash is not None and not isinstance(content_hash, str):
                raise RegistryValidationError(
                    "content_hash must be a string, None, or omitted"
                )
            updates.append("content_hash = ?")
            params.append(content_hash)

        if error_code is not _UNSET:
            if error_code is not None and not isinstance(error_code, str):
                raise RegistryValidationError(
                    "error_code must be a string, None, or omitted"
                )
            updates.append("error_code = ?")
            params.append(error_code)

        if error_detail is not _UNSET:
            if error_detail is not None and not isinstance(error_detail, str):
                raise RegistryValidationError(
                    "error_detail must be a string, None, or omitted"
                )
            updates.append("error_detail = ?")
            params.append(error_detail)

        if not updates:
            return self.get_url(validated_id)

        params.append(validated_id)
        set_clause = ", ".join(updates)
        self._connection.execute(
            f"UPDATE urls SET {set_clause} WHERE id = ?",
            params,
        )

        return self.get_url(validated_id)


__all__ = [
    "SmokeObservationRepository",
]

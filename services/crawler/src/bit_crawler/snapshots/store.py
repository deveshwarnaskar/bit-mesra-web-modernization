"""Immutable, content-addressed snapshot store for raw HTML evidence (CRAWL-010).

This module implements deterministic, immutable filesystem storage for HTML responses
produced by FetchResult (CRAWL-009).

Authoritative layout:
<storage-root>/<run-id>/
??? html/
?   ??? aa/<sha256>.html
??? metadata/
?   ??? aa/<sha256>.json
??? manifests/
    ??? urls.jsonl

Where aa = sha256[:2].

Zero network access, zero database persistence, zero modification of raw bytes.
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bit_crawler.http.models import FetchResult
from bit_crawler.snapshots.errors import (
    InvalidRunIdError,
    InvalidSnapshotHashError,
    SnapshotIntegrityError,
    SnapshotStoreError,
    UnsupportedSnapshotError,
)
from bit_crawler.snapshots.models import SnapshotContentMetadata, SnapshotRecord

RUN_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
SUPPORTED_MEDIA_TYPES = frozenset({"text/html", "application/xhtml+xml"})


def validate_sha256(value: str) -> str:
    """Validate that value is a strictly canonical 64-char lowercase hex SHA-256 hash.

    Rejects non-string types, empty strings, uppercase hex, non-hex, wrong length,
    path traversal attempts, slashes, and whitespace.
    Does NOT silently lowercase or mutate arbitrary values.
    """
    if not isinstance(value, str) or not SHA256_PATTERN.match(value):
        raise InvalidSnapshotHashError(
            f"Invalid snapshot hash '{value}'. "
            "Must be exactly 64 lowercase hex characters."
        )
    return value


def validate_run_id(run_id: str, storage_root: Path) -> str:
    """Validate that run_id conforms to strict path safety invariants.

    Rejects empty strings, '.', '..', separators, path traversal attempts,
    and any path that escapes storage_root.
    """
    if not isinstance(run_id, str) or not RUN_ID_PATTERN.match(run_id):
        raise InvalidRunIdError(
            f"Invalid run_id '{run_id}'. Must match pattern "
            r"[A-Za-z0-9][A-Za-z0-9._-]{0,127} and contain no path separators."
        )
    if run_id in (".", "..") or "/" in run_id or "\\" in run_id:
        raise InvalidRunIdError(
            f"Invalid run_id '{run_id}'. Path separators and dots are rejected."
        )

    root_resolved = storage_root.resolve()
    run_resolved = (storage_root / run_id).resolve()
    try:
        run_resolved.relative_to(root_resolved)
    except ValueError:
        raise InvalidRunIdError(f"run_id '{run_id}' resolves outside storage_root.")
    if run_resolved == root_resolved:
        raise InvalidRunIdError(f"run_id '{run_id}' resolves to storage_root itself.")

    return run_id


def canonicalize_fetched_at(fetched_at: datetime) -> str:
    """Validate and canonicalize a caller-supplied fetched_at to UTC ISO-8601.

    Format: YYYY-MM-DDTHH:MM:SS[.fraction]Z
    Rejects naive datetimes. Never calls datetime.now().
    """
    if not isinstance(fetched_at, datetime):
        raise SnapshotStoreError("fetched_at must be a datetime instance.")
    if fetched_at.tzinfo is None or fetched_at.utcoffset() is None:
        raise SnapshotStoreError(
            "fetched_at must be timezone-aware (naive datetimes are rejected)."
        )

    utc_dt = fetched_at.astimezone(UTC)
    if utc_dt.microsecond:
        return utc_dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    return utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _validate_supported_fetch_result(fetch_result: FetchResult) -> tuple[str, str]:
    """Validate that FetchResult satisfies HTML snapshot requirements.

    Returns (raw_content_type_header, primary_media_type).
    """
    if not isinstance(fetch_result, FetchResult):
        raise UnsupportedSnapshotError(
            f"Expected FetchResult instance, got {type(fetch_result).__name__}."
        )

    method = getattr(fetch_result, "method", "")
    if not isinstance(method, str) or method.upper() != "GET":
        raise UnsupportedSnapshotError(
            f"Unsupported HTTP method '{method}'; only GET snapshots are supported."
        )

    body = getattr(fetch_result, "body", b"")
    if not isinstance(body, bytes) or len(body) == 0:
        raise UnsupportedSnapshotError(
            "Empty body cannot be stored as an HTML snapshot."
        )

    headers = getattr(fetch_result, "headers", None)
    content_type_header = headers.get("content-type") if headers else None
    if (
        not content_type_header
        or not isinstance(content_type_header, str)
        or not content_type_header.strip()
    ):
        raise UnsupportedSnapshotError("Missing or empty Content-Type header.")

    primary_media_type = content_type_header.split(";")[0].strip().lower()
    if primary_media_type not in SUPPORTED_MEDIA_TYPES:
        types_str = ", ".join(sorted(SUPPORTED_MEDIA_TYPES))
        raise UnsupportedSnapshotError(
            f"Unsupported Content-Type '{content_type_header}'. "
            f"Only {types_str} are supported."
        )

    return content_type_header, primary_media_type


class SnapshotStore:
    """Deterministic, immutable content-addressed storage for crawler HTML snapshots.

    Stores raw response bodies indexed by SHA-256 with two-character sharding,
    canonical JSON content metadata, and append-only URL provenance manifests.
    """

    def __init__(self, storage_root: str | Path, *, run_id: str | None = None) -> None:
        self.storage_root = Path(storage_root).resolve()
        self.default_run_id = run_id
        self._lock = threading.Lock()

    def _resolve_run_id(self, run_id: str | None) -> str:
        target_run_id = run_id if run_id is not None else self.default_run_id
        if target_run_id is None:
            raise InvalidRunIdError(
                "run_id must be provided either on SnapshotStore or in store()."
            )
        return validate_run_id(target_run_id, self.storage_root)

    def store(
        self,
        fetch_result: FetchResult,
        *,
        fetched_at: datetime,
        run_id: str | None = None,
    ) -> SnapshotRecord:
        """Store a FetchResult as an immutable content-addressed HTML snapshot.

        Parameters
        ----------
        fetch_result:
            The executed HTTP response from CRAWL-009.
        fetched_at:
            Caller-supplied timezone-aware observation timestamp.
        run_id:
            Crawl run identifier. If omitted, uses SnapshotStore default run_id.

        Returns
        -------
        SnapshotRecord
            Immutable record referencing stored paths, hash, and deduplication.
        """
        effective_run_id = self._resolve_run_id(run_id)
        canonical_dt = canonicalize_fetched_at(fetched_at)
        content_type_header, primary_media_type = _validate_supported_fetch_result(
            fetch_result
        )

        raw_bytes = fetch_result.body
        sha256 = hashlib.sha256(raw_bytes).hexdigest()
        shard = sha256[:2]

        storage_path_rel = f"html/{shard}/{sha256}.html"

        run_dir = self.storage_root / effective_run_id
        body_file = run_dir / "html" / shard / f"{sha256}.html"
        metadata_file = run_dir / "metadata" / shard / f"{sha256}.json"
        manifest_file = run_dir / "manifests" / "urls.jsonl"

        body_file.parent.mkdir(parents=True, exist_ok=True)
        metadata_file.parent.mkdir(parents=True, exist_ok=True)
        manifest_file.parent.mkdir(parents=True, exist_ok=True)

        # 1. Store/verify immutable body
        if body_file.exists():
            existing_bytes = body_file.read_bytes()
            if (
                hashlib.sha256(existing_bytes).hexdigest() != sha256
                or existing_bytes != raw_bytes
            ):
                raise SnapshotIntegrityError(
                    f"Existing snapshot body at {body_file} has mismatched contents."
                )
            deduplicated_body = True
        else:
            try:
                with open(body_file, "xb") as bf:
                    bf.write(raw_bytes)
                deduplicated_body = False
            except FileExistsError:
                existing_bytes = body_file.read_bytes()
                if (
                    hashlib.sha256(existing_bytes).hexdigest() != sha256
                    or existing_bytes != raw_bytes
                ):
                    raise SnapshotIntegrityError(
                        f"Existing snapshot body at {body_file} has mismatched data."
                    )
                deduplicated_body = True

        # 2. Store/verify content metadata sidecar (exact canonical match)
        meta_dict = {
            "byteLength": len(raw_bytes),
            "mediaType": primary_media_type,
            "sha256": sha256,
        }
        canonical_meta_text = json.dumps(meta_dict, indent=2, sort_keys=True) + "\n"

        if metadata_file.exists():
            existing_text = metadata_file.read_text(encoding="utf-8")
            if existing_text != canonical_meta_text:
                raise SnapshotIntegrityError(
                    f"Mismatched metadata at {metadata_file}: "
                    "existing file violates exact canonical serialization."
                )
        else:
            try:
                with open(metadata_file, "x", encoding="utf-8") as mf:
                    mf.write(canonical_meta_text)
            except FileExistsError:
                existing_text = metadata_file.read_text(encoding="utf-8")
                if existing_text != canonical_meta_text:
                    raise SnapshotIntegrityError(
                        f"Mismatched metadata at {metadata_file}: "
                        "existing file violates exact canonical serialization."
                    )

        # 3. Append to URL observation manifest (serialized via thread lock)
        manifest_entry = {
            "attemptCount": fetch_result.attempt_count,
            "contentType": content_type_header,
            "fetchedAt": canonical_dt,
            "normalizedUrl": fetch_result.normalized_url,
            "requestedUrl": fetch_result.requested_url,
            "responseUrl": fetch_result.response_url,
            "runId": effective_run_id,
            "sha256": sha256,
            "statusCode": fetch_result.status_code,
            "storagePath": storage_path_rel,
        }
        manifest_line = json.dumps(manifest_entry, sort_keys=True) + "\n"

        with self._lock:
            with open(manifest_file, "a", encoding="utf-8") as pf:
                pf.write(manifest_line)

        content_metadata = SnapshotContentMetadata(
            sha256=sha256,
            byte_length=len(raw_bytes),
            media_type=primary_media_type,
        )

        return SnapshotRecord(
            sha256=sha256,
            body_path=body_file,
            metadata_path=metadata_file,
            manifest_path=manifest_file,
            storage_path=storage_path_rel,
            deduplicated_body=deduplicated_body,
            run_id=effective_run_id,
            fetched_at=canonical_dt,
            content_metadata=content_metadata,
        )

    def has_body(self, sha256: str, *, run_id: str | None = None) -> bool:
        """Check if an HTML body with sha256 exists in the run."""
        valid_sha = validate_sha256(sha256)
        effective_run_id = self._resolve_run_id(run_id)
        shard = valid_sha[:2]
        body_file = (
            self.storage_root / effective_run_id / "html" / shard / f"{valid_sha}.html"
        )
        return body_file.is_file()

    def get_body(self, sha256: str, *, run_id: str | None = None) -> bytes:
        """Retrieve the exact raw HTML bytes, verifying content integrity."""
        valid_sha = validate_sha256(sha256)
        effective_run_id = self._resolve_run_id(run_id)
        shard = valid_sha[:2]
        body_file = (
            self.storage_root / effective_run_id / "html" / shard / f"{valid_sha}.html"
        )
        if not body_file.is_file():
            raise FileNotFoundError(f"Snapshot body file not found: {body_file}")
        data = body_file.read_bytes()
        if hashlib.sha256(data).hexdigest() != valid_sha:
            raise SnapshotIntegrityError(f"Corrupted snapshot body file at {body_file}")
        return data

    def get_metadata(
        self, sha256: str, *, run_id: str | None = None
    ) -> SnapshotContentMetadata:
        """Retrieve and parse the content metadata object, verifying integrity."""
        valid_sha = validate_sha256(sha256)
        effective_run_id = self._resolve_run_id(run_id)
        shard = valid_sha[:2]
        meta_file = (
            self.storage_root
            / effective_run_id
            / "metadata"
            / shard
            / f"{valid_sha}.json"
        )
        if not meta_file.is_file():
            raise FileNotFoundError(f"Snapshot metadata file not found: {meta_file}")
        raw_text = meta_file.read_text(encoding="utf-8")
        try:
            data = json.loads(raw_text)
        except Exception as exc:
            raise SnapshotIntegrityError(
                f"Corrupted metadata JSON at {meta_file}: {exc}"
            ) from exc
        if data.get("sha256") != valid_sha:
            raise SnapshotIntegrityError(f"Metadata file at {meta_file} hash mismatch")
        canonical_expected = (
            json.dumps(
                {
                    "byteLength": data["byteLength"],
                    "mediaType": data["mediaType"],
                    "sha256": valid_sha,
                },
                indent=2,
                sort_keys=True,
            )
            + "\n"
        )
        if raw_text != canonical_expected:
            raise SnapshotIntegrityError(
                f"Metadata file at {meta_file} violates canonical exact serialization."
            )
        return SnapshotContentMetadata(
            sha256=valid_sha,
            byte_length=data["byteLength"],
            media_type=data["mediaType"],
        )

    def read_manifest(self, run_id: str | None = None) -> list[dict[str, Any]]:
        """Read and return all recorded observation entries from the manifest."""
        effective_run_id = self._resolve_run_id(run_id)
        manifest_file = (
            self.storage_root / effective_run_id / "manifests" / "urls.jsonl"
        )
        if not manifest_file.is_file():
            return []
        entries: list[dict[str, Any]] = []
        with self._lock:
            with open(manifest_file, encoding="utf-8") as f:
                for line in f:
                    line_str = line.strip()
                    if line_str:
                        entries.append(json.loads(line_str))
        return entries

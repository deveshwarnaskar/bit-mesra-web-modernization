"""Core data models and enums for the deterministic extractor framework (CRAWL-018)."""

from __future__ import annotations

import copy
import urllib.parse
from collections.abc import Mapping, Sequence
from datetime import datetime
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EntityType(StrEnum):
    """Canonical entity types matching CONTRACT-002 entityType values exactly."""

    CAMPUS = "campus"
    DEPARTMENT = "department"
    PROGRAM = "program"
    PERSON = "person"
    NOTICE = "notice"
    EVENT = "event"
    NEWS = "news"
    DOCUMENT = "document"
    GENERIC_PAGE = "generic-page"
    ACHIEVEMENT = "achievement"
    PUBLICATION = "publication"


class VerificationState(StrEnum):
    """Verification states for source provenance matching common.schema.json."""

    AUTOMATIC = "automatic"
    HUMAN_REVIEWED = "human-reviewed"
    BIT_VERIFIED = "bit-verified"


class ExtractionConfidence(StrEnum):
    """Pipeline quality confidence for an extraction result."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ExtractionReviewState(StrEnum):
    """Review requirement state for an extraction result."""

    ACCEPTED = "accepted"
    REVIEW_REQUIRED = "review-required"


class ExtractionSource(BaseModel):
    """Immutable raw extraction input evidence."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source_url: str
    source_snapshot_id: str
    source_sha256: str
    raw_html: bytes
    route_family: str | None = None

    @field_validator("source_url")
    @classmethod
    def _validate_source_url(cls, v: str) -> str:
        if not isinstance(v, str):
            raise ValueError("source_url must be a string")
        if not v:
            raise ValueError("source_url cannot be empty")
        if v != v.strip():
            raise ValueError("source_url cannot contain leading or trailing whitespace")
        if any(c.isspace() for c in v):
            raise ValueError("source_url cannot contain whitespace")

        parsed = urllib.parse.urlsplit(v)
        if parsed.scheme not in ("http", "https"):
            raise ValueError(
                f"source_url scheme must be http or https, got {parsed.scheme!r}"
            )
        if not parsed.netloc:
            raise ValueError("source_url must contain a network location (authority)")
        try:
            hostname = parsed.hostname
        except ValueError as err:
            raise ValueError(
                f"source_url contains an invalid authority: {err}"
            ) from err
        if not hostname:
            raise ValueError("source_url must contain a valid hostname")
        try:
            _ = parsed.port
        except ValueError as err:
            raise ValueError(f"source_url contains an invalid port: {err}") from err
        return v

    @field_validator("source_snapshot_id")
    @classmethod
    def _validate_source_snapshot_id(cls, v: str) -> str:
        if not isinstance(v, str) or not v or not v.strip():
            raise ValueError("source_snapshot_id must be a non-empty string")
        return v

    @field_validator("source_sha256")
    @classmethod
    def _validate_source_sha256(cls, v: str) -> str:
        if (
            not isinstance(v, str)
            or len(v) != 64
            or not all(c in "0123456789abcdefABCDEF" for c in v)
        ):
            raise ValueError("source_sha256 must be exactly 64 hexadecimal characters")
        return v

    @field_validator("raw_html")
    @classmethod
    def _validate_raw_html(cls, v: bytes) -> bytes:
        if not isinstance(v, bytes) or len(v) == 0:
            raise ValueError("raw_html must be non-empty bytes")
        return v

    @field_validator("route_family")
    @classmethod
    def _validate_route_family(cls, v: str | None) -> str | None:
        if v is not None and (not isinstance(v, str) or not v or not v.strip()):
            raise ValueError("route_family when present must be a non-empty string")
        return v


class SourceProvenance(BaseModel):
    """Source provenance model matching common.schema.json sourceProvenance contract."""

    model_config = ConfigDict(frozen=True, extra="forbid", populate_by_name=True)

    source_url: str = Field(alias="sourceUrl")
    source_snapshot_id: str = Field(alias="sourceSnapshotId")
    source_sha256: str = Field(alias="sourceSha256")
    extracted_at: str = Field(alias="extractedAt")
    extractor_id: str = Field(alias="extractorId")
    extractor_version: str = Field(alias="extractorVersion")
    verification: VerificationState = Field(
        default=VerificationState.AUTOMATIC, alias="verification"
    )

    @field_validator("source_url")
    @classmethod
    def _validate_source_url(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("sourceUrl must be a non-empty string")
        return v

    @field_validator("source_snapshot_id")
    @classmethod
    def _validate_source_snapshot_id(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("sourceSnapshotId must be a non-empty string")
        return v

    @field_validator("source_sha256")
    @classmethod
    def _validate_source_sha256(cls, v: str) -> str:
        if (
            not isinstance(v, str)
            or len(v) != 64
            or not all(c in "0123456789abcdefABCDEF" for c in v)
        ):
            raise ValueError("sourceSha256 must be exactly 64 hexadecimal characters")
        return v

    @field_validator("extracted_at")
    @classmethod
    def _validate_extracted_at(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError(
                "extractedAt must be a non-empty ISO-8601 timestamp string"
            )
        try:
            dt = datetime.fromisoformat(v)
        except Exception as err:
            raise ValueError(
                f"extractedAt must be a valid ISO-8601 string: {err}"
            ) from err
        if dt.tzinfo is None or dt.tzinfo.utcoffset(dt) is None:
            raise ValueError("extractedAt must include timezone information")
        return v

    @field_validator("extractor_id")
    @classmethod
    def _validate_extractor_id(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("extractorId must be a non-empty string")
        return v

    @field_validator("extractor_version")
    @classmethod
    def _validate_extractor_version(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("extractorVersion must be a non-empty string")
        return v


def build_source_provenance(
    source: ExtractionSource,
    *,
    extracted_at: datetime,
    extractor_id: str,
    extractor_version: str,
    verification: VerificationState = VerificationState.AUTOMATIC,
) -> SourceProvenance:
    """Deterministic builder for SourceProvenance from an ExtractionSource."""
    if not isinstance(extracted_at, datetime):
        raise TypeError("extracted_at must be a datetime instance")
    if (
        extracted_at.tzinfo is None
        or extracted_at.tzinfo.utcoffset(extracted_at) is None
    ):
        raise ValueError("extracted_at must be timezone-aware")
    if not isinstance(extractor_id, str) or not extractor_id.strip():
        raise ValueError("extractor_id must be a non-empty string")
    if not isinstance(extractor_version, str) or not extractor_version.strip():
        raise ValueError("extractor_version must be a non-empty string")
    if not isinstance(verification, VerificationState):
        verification = VerificationState(verification)

    iso_timestamp = extracted_at.isoformat()

    return SourceProvenance(
        sourceUrl=source.source_url,
        sourceSnapshotId=source.source_snapshot_id,
        sourceSha256=source.source_sha256,
        extractedAt=iso_timestamp,
        extractorId=extractor_id,
        extractorVersion=extractor_version,
        verification=verification,
    )


def _deep_freeze(value: Any) -> Any:
    """Recursively freeze JSON-like normalized entity payloads."""
    if isinstance(value, SourceProvenance):
        return value
    if isinstance(value, Mapping):
        return MappingProxyType(
            {key: _deep_freeze(item) for key, item in value.items()}
        )
    if isinstance(value, (list, tuple)):
        return tuple(_deep_freeze(item) for item in value)
    return copy.deepcopy(value)


def _deep_thaw(value: Any) -> Any:
    """Return a fresh JSON-compatible copy of a frozen entity payload."""
    if isinstance(value, SourceProvenance):
        return value.model_dump(mode="json", by_alias=True)
    if isinstance(value, Mapping):
        return {key: _deep_thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_deep_thaw(item) for item in value]
    return copy.deepcopy(value)


class ExtractionResult(BaseModel):
    """Immutable result emitted by an extractor."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    entity_type: EntityType
    entity: Mapping[str, Any]
    confidence: ExtractionConfidence
    review_state: ExtractionReviewState
    review_reasons: tuple[str, ...] = Field(default_factory=tuple)

    @field_validator("entity", mode="before")
    @classmethod
    def _validate_and_copy_entity(cls, v: Any) -> dict[str, Any]:
        if not isinstance(v, Mapping) or len(v) == 0:
            raise ValueError("entity must be a non-empty mapping")
        return copy.deepcopy(dict(v))

    def model_post_init(self, __context: Any) -> None:
        """Deep-freeze the validated entity payload against post-validation mutation."""
        object.__setattr__(self, "entity", _deep_freeze(self.entity))

    @field_validator("review_reasons", mode="before")
    @classmethod
    def _validate_review_reasons(cls, v: Any) -> tuple[str, ...]:
        if v is None:
            return ()
        if isinstance(v, (list, tuple)):
            reasons: list[str] = []
            for item in v:
                if not isinstance(item, str) or not item.strip():
                    raise ValueError("review reasons must be non-empty strings")
                reasons.append(item)
            return tuple(reasons)
        raise ValueError("review_reasons must be a sequence of strings")

    @model_validator(mode="after")
    def _validate_invariants(self) -> Self:
        if self.review_state == ExtractionReviewState.ACCEPTED:
            if len(self.review_reasons) != 0:
                raise ValueError(
                    "accepted extraction result must have zero review reasons"
                )
        elif self.review_state == ExtractionReviewState.REVIEW_REQUIRED:
            if len(self.review_reasons) == 0:
                raise ValueError(
                    "review-required extraction result must have at least one "
                    "review reason"
                )

        if "entityType" not in self.entity:
            raise ValueError("entity mapping must contain 'entityType' field")
        if self.entity["entityType"] != self.entity_type.value:
            raise ValueError(
                f"entity['entityType'] ({self.entity['entityType']!r}) must match "
                f"entity_type ({self.entity_type.value!r})"
            )

        if "provenance" not in self.entity:
            raise ValueError("entity mapping must contain 'provenance' field")
        prov_list = self.entity["provenance"]
        if (
            not isinstance(prov_list, Sequence)
            or isinstance(prov_list, (str, bytes))
            or len(prov_list) == 0
        ):
            raise ValueError("entity['provenance'] must be a non-empty sequence")

        for idx, entry in enumerate(prov_list):
            try:
                if isinstance(entry, SourceProvenance):
                    pass
                elif isinstance(entry, Mapping):
                    SourceProvenance.model_validate(dict(entry))
                else:
                    raise ValueError(
                        f"entry at index {idx} is not a valid provenance record"
                    )
            except Exception as err:
                raise ValueError(
                    f"entity provenance entry {idx} failed SourceProvenance "
                    f"validation: {err}"
                ) from err

        return self

    def to_contract_dict(self) -> dict[str, Any]:
        """Return a fresh mutable JSON-compatible copy of the frozen payload."""
        contract_entity = _deep_thaw(self.entity)
        if not isinstance(contract_entity, dict):
            raise TypeError("frozen entity payload did not thaw to a dictionary")
        return contract_entity

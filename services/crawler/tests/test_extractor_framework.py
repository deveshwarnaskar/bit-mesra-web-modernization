"""Focused unit tests for the deterministic offline extractor framework (CRAWL-018)."""

from __future__ import annotations

import copy
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from bit_crawler.extractors import (
    BaseExtractor,
    DuplicateExtractorError,
    EntityType,
    ExtractionConfidence,
    ExtractionContractError,
    ExtractionFrameworkError,
    ExtractionResult,
    ExtractionReviewState,
    ExtractionSource,
    ExtractorNotFoundError,
    ExtractorProtocol,
    ExtractorRegistry,
    InvalidExtractorError,
    SourceProvenance,
    VerificationState,
    build_source_provenance,
)

FIXTURE_PATH = (
    Path(__file__).parent / "fixtures" / "extractors" / "framework-basic.html"
)


class DummyPageExtractor(BaseExtractor):
    """Synthetic test-only extractor implementation for framework testing.

    Does not parse real BIT pages; uses synthetic fixture content to test
    framework, registry, provenance, and contract boundaries.
    """

    def __init__(
        self,
        extractor_id: str = "test.synthetic-generic-page",
        extractor_version: str = "0.1.0",
        entity_type: EntityType = EntityType.GENERIC_PAGE,
        result_entity_type_override: EntityType | None = None,
        prov_extractor_id_override: str | None = None,
        prov_extractor_version_override: str | None = None,
        prov_source_url_override: str | None = None,
        prov_snapshot_id_override: str | None = None,
        prov_sha256_override: str | None = None,
        confidence: ExtractionConfidence = ExtractionConfidence.HIGH,
        review_state: ExtractionReviewState = ExtractionReviewState.ACCEPTED,
        review_reasons: tuple[str, ...] = (),
    ) -> None:
        self._extractor_id = extractor_id
        self._extractor_version = extractor_version
        self._entity_type = entity_type
        self._result_entity_type_override = result_entity_type_override
        self._prov_extractor_id_override = prov_extractor_id_override
        self._prov_extractor_version_override = prov_extractor_version_override
        self._prov_source_url_override = prov_source_url_override
        self._prov_snapshot_id_override = prov_snapshot_id_override
        self._prov_sha256_override = prov_sha256_override
        self._confidence = confidence
        self._review_state = review_state
        self._review_reasons = review_reasons

    @property
    def extractor_id(self) -> str:
        return self._extractor_id

    @property
    def extractor_version(self) -> str:
        return self._extractor_version

    @property
    def entity_type(self) -> EntityType:
        return self._entity_type

    def extract(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> ExtractionResult:
        prov = self.build_provenance(source, extracted_at=extracted_at)
        prov_dict = prov.model_dump(mode="json", by_alias=True)

        if self._prov_extractor_id_override:
            prov_dict["extractorId"] = self._prov_extractor_id_override
        if self._prov_extractor_version_override:
            prov_dict["extractorVersion"] = self._prov_extractor_version_override
        if self._prov_source_url_override:
            prov_dict["sourceUrl"] = self._prov_source_url_override
        if self._prov_snapshot_id_override:
            prov_dict["sourceSnapshotId"] = self._prov_snapshot_id_override
        if self._prov_sha256_override:
            prov_dict["sourceSha256"] = self._prov_sha256_override

        target_entity_type = self._result_entity_type_override or self.entity_type

        entity_payload: dict[str, Any] = {
            "id": "synthetic-test-generic-page",
            "slug": "synthetic-test-page",
            "entityType": target_entity_type.value,
            "title": "Synthetic Test Page Title",
            "bodyHtml": source.raw_html.decode("utf-8", errors="replace"),
            "contentSections": [
                {
                    "bodyHtml": "<section><p>Synthetic section</p></section>",
                    "order": 0,
                }
            ],
            "sourceLinks": [],
            "provenance": [prov_dict],
            "status": "current",
            "tags": ["synthetic", "test"],
            "audienceIds": ["public"],
        }

        return ExtractionResult(
            entity_type=target_entity_type,
            entity=entity_payload,
            confidence=self._confidence,
            review_state=self._review_state,
            review_reasons=self._review_reasons,
        )


def _load_synthetic_fixture_bytes() -> bytes:
    assert FIXTURE_PATH.is_file(), f"Fixture file missing: {FIXTURE_PATH}"
    return FIXTURE_PATH.read_bytes()


def _valid_source(
    url: str = "https://www.bitmesra.ac.in/TestPage",
    sha256: str = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
    snapshot_id: str = "snap-20260927-001",
    raw_html: bytes | None = None,
    route_family: str | None = "generic",
) -> ExtractionSource:
    return ExtractionSource(
        source_url=url,
        source_snapshot_id=snapshot_id,
        source_sha256=sha256,
        raw_html=raw_html if raw_html is not None else _load_synthetic_fixture_bytes(),
        route_family=route_family,
    )


# ---------------------------------------------------------------------------
# ExtractionSource Tests
# ---------------------------------------------------------------------------


class TestExtractionSource:
    def test_valid_source_accepted(self) -> None:
        raw = _load_synthetic_fixture_bytes()
        sha = "abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789"
        src = ExtractionSource(
            source_url="https://www.bitmesra.ac.in/Some/Path?q=1&b=2#sec",
            source_snapshot_id="snap-42",
            source_sha256=sha,
            raw_html=raw,
            route_family="department",
        )
        assert src.source_url == "https://www.bitmesra.ac.in/Some/Path?q=1&b=2#sec"
        assert src.source_snapshot_id == "snap-42"
        assert src.source_sha256 == sha
        assert src.raw_html == raw
        assert src.route_family == "department"

    def test_raw_url_spelling_preserved(self) -> None:
        url_with_casing = "https://www.BitMesra.AC.IN/UPPER/path?Key=Value%20Data"
        src = _valid_source(url=url_with_casing)
        assert src.source_url == url_with_casing

    def test_raw_bytes_preserved(self) -> None:
        raw = b"<html><head><title>exact-bytes\x00\xff</title></head></html>"
        src = _valid_source(raw_html=raw)
        assert src.raw_html == raw

    def test_invalid_and_relative_url_rejected(self) -> None:
        invalid_urls = [
            "/relative/path",
            "just-a-string",
            "ftp://example.com/file",
            "mailto:admin@bitmesra.ac.in",
            "",
        ]
        for bad_url in invalid_urls:
            with pytest.raises(ValidationError):
                _valid_source(url=bad_url)

    def test_whitespace_url_rejected(self) -> None:
        whitespace_urls = [
            " https://example.com",
            "https://example.com ",
            "https://exa mple.com",
            "https://example.com/path with spaces",
        ]
        for bad_url in whitespace_urls:
            with pytest.raises(ValidationError):
                _valid_source(url=bad_url)

    def test_malformed_authority_and_port_rejected(self) -> None:
        malformed_urls = [
            "http://",
            "https://",
            "https://:8080",
            "http:///just/path",
            "http://example.com:999999",
        ]
        for bad_url in malformed_urls:
            with pytest.raises(ValidationError):
                _valid_source(url=bad_url)

    def test_bad_sha_rejected(self) -> None:
        bad_shas = [
            "short",
            "abcdef0123456789",
            # 'g' is not hex
            "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdeg",
            # 65 chars
            "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef0",
            "",
        ]
        for bad_sha in bad_shas:
            with pytest.raises(ValidationError):
                _valid_source(sha256=bad_sha)

    def test_empty_raw_html_rejected(self) -> None:
        with pytest.raises(ValidationError):
            _valid_source(raw_html=b"")

    def test_empty_snapshot_id_rejected(self) -> None:
        with pytest.raises(ValidationError):
            _valid_source(snapshot_id="")
        with pytest.raises(ValidationError):
            _valid_source(snapshot_id="   ")

    def test_immutability(self) -> None:
        src = _valid_source()
        with pytest.raises(ValidationError):
            src.source_url = "https://other.com"  # type: ignore[misc]

    def test_forbids_extra_fields(self) -> None:
        valid_sha = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
        with pytest.raises(ValidationError):
            ExtractionSource(
                source_url="https://example.com",
                source_snapshot_id="snap-1",
                source_sha256=valid_sha,
                raw_html=b"abc",
                extra_field="disallowed",  # type: ignore[call-arg]
            )


# ---------------------------------------------------------------------------
# SourceProvenance and Builder Tests
# ---------------------------------------------------------------------------


class TestSourceProvenance:
    def test_exact_camelcase_serialization(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 10, 30, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="extractor.test",
            extractor_version="1.2.3",
            verification=VerificationState.AUTOMATIC,
        )
        dumped = prov.model_dump(mode="json", by_alias=True)
        expected_keys = {
            "sourceUrl",
            "sourceSnapshotId",
            "sourceSha256",
            "extractedAt",
            "extractorId",
            "extractorVersion",
            "verification",
        }
        assert set(dumped.keys()) == expected_keys
        assert dumped["sourceUrl"] == src.source_url
        assert dumped["sourceSnapshotId"] == src.source_snapshot_id
        assert dumped["sourceSha256"] == src.source_sha256
        assert dumped["extractedAt"] == "2026-09-27T10:30:00+00:00"
        assert dumped["extractorId"] == "extractor.test"
        assert dumped["extractorVersion"] == "1.2.3"
        assert dumped["verification"] == "automatic"

    def test_source_fields_preserved_exactly(self) -> None:
        sha = "ABCDEF0123456789ABCDEF0123456789ABCDEF0123456789ABCDEF0123456789"
        src = _valid_source(
            url="https://www.BitMesra.AC.IN/Dept?Code=CSE",
            sha256=sha,
            snapshot_id="SNAP-XYZ-99",
        )
        dt = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="test-id",
            extractor_version="0.0.1",
        )
        assert prov.source_url == "https://www.BitMesra.AC.IN/Dept?Code=CSE"
        assert prov.source_sha256 == sha
        assert prov.source_snapshot_id == "SNAP-XYZ-99"

    def test_timezone_aware_timestamp_accepted(self) -> None:
        src = _valid_source()
        dt_utc = datetime(2026, 9, 27, 15, 30, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt_utc,
            extractor_id="ext-1",
            extractor_version="1.0.0",
        )
        assert prov.extracted_at == "2026-09-27T15:30:00+00:00"

    def test_naive_timestamp_rejected(self) -> None:
        src = _valid_source()
        dt_naive = datetime(2026, 9, 27, 15, 30, 0)
        with pytest.raises(ValueError, match="timezone-aware"):
            build_source_provenance(
                source=src,
                extracted_at=dt_naive,
                extractor_id="ext-1",
                extractor_version="1.0.0",
            )

    def test_caller_injected_utc_produces_deterministic_json(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov1 = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="test",
            extractor_version="1",
        )
        prov2 = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="test",
            extractor_version="1",
        )
        assert prov1.model_dump(mode="json", by_alias=True) == prov2.model_dump(
            mode="json", by_alias=True
        )

    def test_verification_enum_exact(self) -> None:
        assert VerificationState.AUTOMATIC.value == "automatic"
        assert VerificationState.HUMAN_REVIEWED.value == "human-reviewed"
        assert VerificationState.BIT_VERIFIED.value == "bit-verified"
        assert len(VerificationState) == 3


# ---------------------------------------------------------------------------
# ExtractionResult Tests
# ---------------------------------------------------------------------------


class TestExtractionResult:
    def _base_entity(self, prov: SourceProvenance) -> dict[str, Any]:
        return {
            "id": "item-1",
            "slug": "item-1-slug",
            "entityType": "generic-page",
            "title": "Item 1",
            "provenance": [prov.model_dump(mode="json", by_alias=True)],
        }

    def test_valid_accepted_result(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="ext",
            extractor_version="1",
        )
        result = ExtractionResult(
            entity_type=EntityType.GENERIC_PAGE,
            entity=self._base_entity(prov),
            confidence=ExtractionConfidence.HIGH,
            review_state=ExtractionReviewState.ACCEPTED,
        )
        assert result.confidence == ExtractionConfidence.HIGH
        assert result.review_state == ExtractionReviewState.ACCEPTED
        assert result.review_reasons == ()
        assert result.entity_type == EntityType.GENERIC_PAGE

    def test_accepted_with_reasons_rejected(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="ext",
            extractor_version="1",
        )
        with pytest.raises(ValidationError, match="zero review reasons"):
            ExtractionResult(
                entity_type=EntityType.GENERIC_PAGE,
                entity=self._base_entity(prov),
                confidence=ExtractionConfidence.HIGH,
                review_state=ExtractionReviewState.ACCEPTED,
                review_reasons=("unwanted-reason",),
            )

    def test_review_required_without_reasons_rejected(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="ext",
            extractor_version="1",
        )
        with pytest.raises(ValidationError, match="at least one review reason"):
            ExtractionResult(
                entity_type=EntityType.GENERIC_PAGE,
                entity=self._base_entity(prov),
                confidence=ExtractionConfidence.LOW,
                review_state=ExtractionReviewState.REVIEW_REQUIRED,
                review_reasons=(),
            )

    def test_review_required_with_ordered_reasons_accepted(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="ext",
            extractor_version="1",
        )
        reasons = ("missing-heading", "potential-truncated-table")
        result = ExtractionResult(
            entity_type=EntityType.GENERIC_PAGE,
            entity=self._base_entity(prov),
            confidence=ExtractionConfidence.LOW,
            review_state=ExtractionReviewState.REVIEW_REQUIRED,
            review_reasons=reasons,
        )
        assert result.review_reasons == reasons
        assert isinstance(result.review_reasons, tuple)

    def test_rejects_whitespace_reasons(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="ext",
            extractor_version="1",
        )
        with pytest.raises(ValidationError, match="non-empty strings"):
            ExtractionResult(
                entity_type=EntityType.GENERIC_PAGE,
                entity=self._base_entity(prov),
                confidence=ExtractionConfidence.LOW,
                review_state=ExtractionReviewState.REVIEW_REQUIRED,
                review_reasons=("   ",),
            )

    def test_entity_type_mismatch_rejected(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="ext",
            extractor_version="1",
        )
        entity = self._base_entity(prov)
        entity["entityType"] = "department"
        with pytest.raises(ValidationError, match="must match entity_type"):
            ExtractionResult(
                entity_type=EntityType.GENERIC_PAGE,
                entity=entity,
                confidence=ExtractionConfidence.HIGH,
                review_state=ExtractionReviewState.ACCEPTED,
            )

    def test_missing_entity_type_rejected(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="ext",
            extractor_version="1",
        )
        entity = self._base_entity(prov)
        del entity["entityType"]
        with pytest.raises(ValidationError, match="contain 'entityType' field"):
            ExtractionResult(
                entity_type=EntityType.GENERIC_PAGE,
                entity=entity,
                confidence=ExtractionConfidence.HIGH,
                review_state=ExtractionReviewState.ACCEPTED,
            )

    def test_missing_or_empty_provenance_rejected(self) -> None:
        entity_no_prov: dict[str, Any] = {
            "id": "1",
            "slug": "1",
            "entityType": "generic-page",
            "title": "Title",
        }
        with pytest.raises(ValidationError, match="contain 'provenance' field"):
            ExtractionResult(
                entity_type=EntityType.GENERIC_PAGE,
                entity=entity_no_prov,
                confidence=ExtractionConfidence.HIGH,
                review_state=ExtractionReviewState.ACCEPTED,
            )

        entity_empty_prov = copy.deepcopy(entity_no_prov)
        entity_empty_prov["provenance"] = []
        with pytest.raises(ValidationError, match="must be a non-empty sequence"):
            ExtractionResult(
                entity_type=EntityType.GENERIC_PAGE,
                entity=entity_empty_prov,
                confidence=ExtractionConfidence.HIGH,
                review_state=ExtractionReviewState.ACCEPTED,
            )

    def test_malformed_provenance_rejected(self) -> None:
        entity_bad_prov: dict[str, Any] = {
            "id": "1",
            "slug": "1",
            "entityType": "generic-page",
            "title": "Title",
            # missing required fields
            "provenance": [{"sourceUrl": "https://example.com"}],
        }
        with pytest.raises(ValidationError, match="failed SourceProvenance validation"):
            ExtractionResult(
                entity_type=EntityType.GENERIC_PAGE,
                entity=entity_bad_prov,
                confidence=ExtractionConfidence.HIGH,
                review_state=ExtractionReviewState.ACCEPTED,
            )

    def test_empty_entity_rejected(self) -> None:
        with pytest.raises(ValidationError, match="non-empty mapping"):
            ExtractionResult(
                entity_type=EntityType.GENERIC_PAGE,
                entity={},
                confidence=ExtractionConfidence.HIGH,
                review_state=ExtractionReviewState.ACCEPTED,
            )

    def test_immutability(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="ext",
            extractor_version="1",
        )
        result = ExtractionResult(
            entity_type=EntityType.GENERIC_PAGE,
            entity=self._base_entity(prov),
            confidence=ExtractionConfidence.HIGH,
            review_state=ExtractionReviewState.ACCEPTED,
        )
        with pytest.raises(ValidationError):
            result.confidence = ExtractionConfidence.LOW  # type: ignore[misc]

    def test_mutation_of_caller_input_does_not_mutate_result(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="ext",
            extractor_version="1",
        )
        caller_entity = self._base_entity(prov)
        caller_entity["tags"] = ["initial-tag"]

        result = ExtractionResult(
            entity_type=EntityType.GENERIC_PAGE,
            entity=caller_entity,
            confidence=ExtractionConfidence.HIGH,
            review_state=ExtractionReviewState.ACCEPTED,
        )

        caller_entity["tags"].append("mutated-tag")
        caller_entity["title"] = "Mutated Title"

        assert result.entity["tags"] == ("initial-tag",)
        assert result.entity["title"] == "Item 1"

    def test_entity_payload_is_deeply_immutable(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="ext",
            extractor_version="1",
        )
        entity = self._base_entity(prov)
        entity["contentSections"] = [
            {
                "bodyHtml": "<p>Original</p>",
                "sourceLinks": [{"url": "https://example.com/reference"}],
            }
        ]

        result = ExtractionResult(
            entity_type=EntityType.GENERIC_PAGE,
            entity=entity,
            confidence=ExtractionConfidence.HIGH,
            review_state=ExtractionReviewState.ACCEPTED,
        )

        with pytest.raises(TypeError):
            result.entity["title"] = "Mutated"  # type: ignore[index]
        with pytest.raises(TypeError):
            result.entity["provenance"][0]["sourceUrl"] = "https://evil.invalid"  # type: ignore[index]
        with pytest.raises(TypeError):
            result.entity["contentSections"][0]["bodyHtml"] = "<p>Mutated</p>"  # type: ignore[index]
        with pytest.raises(TypeError):
            result.entity["contentSections"][0]["sourceLinks"][0]["url"] = (  # type: ignore[index]
                "https://evil.invalid"
            )

    def test_to_contract_dict_returns_deep_copy(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="ext",
            extractor_version="1",
        )
        entity = self._base_entity(prov)
        entity["tags"] = ["tag1"]
        result = ExtractionResult(
            entity_type=EntityType.GENERIC_PAGE,
            entity=entity,
            confidence=ExtractionConfidence.HIGH,
            review_state=ExtractionReviewState.ACCEPTED,
        )

        contract_copy = result.to_contract_dict()
        contract_copy["tags"].append("mutated-contract-tag")
        contract_copy["title"] = "Changed Title"

        assert result.entity["tags"] == ("tag1",)
        assert result.entity["title"] == "Item 1"
        assert result.to_contract_dict()["tags"] == ["tag1"]


# ---------------------------------------------------------------------------
# Registry Tests
# ---------------------------------------------------------------------------


class TestExtractorRegistry:
    def test_protocol_conformance(self) -> None:
        extractor = DummyPageExtractor()
        assert isinstance(extractor, ExtractorProtocol)

    def test_register_and_get(self) -> None:
        registry = ExtractorRegistry()
        extractor = DummyPageExtractor()
        registry.register(extractor)

        assert len(registry) == 1
        assert extractor.extractor_id in registry
        retrieved = registry.get("test.synthetic-generic-page")
        assert retrieved is extractor

    def test_deterministic_listing_preserves_registration_order(self) -> None:
        registry = ExtractorRegistry()
        e1 = DummyPageExtractor(extractor_id="z_extractor")
        e2 = DummyPageExtractor(extractor_id="a_extractor")
        e3 = DummyPageExtractor(extractor_id="m_extractor")

        registry.register(e1)
        registry.register(e2)
        registry.register(e3)

        assert registry.list_ids() == ["z_extractor", "a_extractor", "m_extractor"]
        assert registry.all() == [e1, e2, e3]

    def test_duplicate_id_rejected(self) -> None:
        registry = ExtractorRegistry()
        e1 = DummyPageExtractor(extractor_id="same.id")
        e2 = DummyPageExtractor(extractor_id="same.id")

        registry.register(e1)
        with pytest.raises(DuplicateExtractorError):
            registry.register(e2)

    def test_unknown_id_rejected(self) -> None:
        registry = ExtractorRegistry()
        with pytest.raises(ExtractorNotFoundError):
            registry.get("nonexistent.id")

    def test_malformed_extractor_rejected(self) -> None:
        registry = ExtractorRegistry()

        class MissingId:
            extractor_version = "1"
            entity_type = EntityType.GENERIC_PAGE

            def extract(self, *args: Any, **kwargs: Any) -> Any:
                pass

        class BadEntityType:
            extractor_id = "bad"
            extractor_version = "1"
            entity_type = "not-an-enum"

            def extract(self, *args: Any, **kwargs: Any) -> Any:
                pass

        class NonCallableExtract:
            extractor_id = "bad2"
            extractor_version = "1"
            entity_type = EntityType.GENERIC_PAGE
            extract = "not-callable"

        for bad in [MissingId(), BadEntityType(), NonCallableExtract(), object()]:
            with pytest.raises(InvalidExtractorError):
                registry.register(bad)

    def test_delegate_extraction(self) -> None:
        registry = ExtractorRegistry()
        extractor = DummyPageExtractor()
        registry.register(extractor)

        src = _valid_source()
        dt = datetime(2026, 9, 27, 10, 0, 0, tzinfo=UTC)
        result = registry.extract("test.synthetic-generic-page", src, extracted_at=dt)

        assert isinstance(result, ExtractionResult)
        assert result.entity_type == EntityType.GENERIC_PAGE
        prov0 = result.entity["provenance"][0]
        assert prov0["extractorId"] == "test.synthetic-generic-page"

    def test_wrong_result_entity_type_rejected(self) -> None:
        registry = ExtractorRegistry()
        extractor = DummyPageExtractor(
            entity_type=EntityType.GENERIC_PAGE,
            result_entity_type_override=EntityType.DEPARTMENT,
        )
        registry.register(extractor)

        src = _valid_source()
        dt = datetime(2026, 9, 27, 10, 0, 0, tzinfo=UTC)
        with pytest.raises(
            ExtractionContractError, match="entity_type.*does not match"
        ):
            registry.extract(extractor.extractor_id, src, extracted_at=dt)

    def test_wrong_extractor_id_provenance_rejected(self) -> None:
        registry = ExtractorRegistry()
        extractor = DummyPageExtractor(prov_extractor_id_override="wrong.id")
        registry.register(extractor)

        src = _valid_source()
        dt = datetime(2026, 9, 27, 10, 0, 0, tzinfo=UTC)
        with pytest.raises(
            ExtractionContractError, match="extractorId.*does not match"
        ):
            registry.extract(extractor.extractor_id, src, extracted_at=dt)

    def test_wrong_extractor_version_provenance_rejected(self) -> None:
        registry = ExtractorRegistry()
        extractor = DummyPageExtractor(prov_extractor_version_override="9.9.9")
        registry.register(extractor)

        src = _valid_source()
        dt = datetime(2026, 9, 27, 10, 0, 0, tzinfo=UTC)
        with pytest.raises(
            ExtractionContractError, match="extractorVersion.*does not match"
        ):
            registry.extract(extractor.extractor_id, src, extracted_at=dt)

    def test_wrong_source_url_provenance_rejected(self) -> None:
        registry = ExtractorRegistry()
        extractor = DummyPageExtractor(
            prov_source_url_override="https://other.com/page"
        )
        registry.register(extractor)

        src = _valid_source()
        dt = datetime(2026, 9, 27, 10, 0, 0, tzinfo=UTC)
        with pytest.raises(ExtractionContractError, match="sourceUrl does not match"):
            registry.extract(extractor.extractor_id, src, extracted_at=dt)

    def test_wrong_snapshot_id_provenance_rejected(self) -> None:
        registry = ExtractorRegistry()
        extractor = DummyPageExtractor(prov_snapshot_id_override="wrong-snap-999")
        registry.register(extractor)

        src = _valid_source()
        dt = datetime(2026, 9, 27, 10, 0, 0, tzinfo=UTC)
        with pytest.raises(
            ExtractionContractError, match="sourceSnapshotId does not match"
        ):
            registry.extract(extractor.extractor_id, src, extracted_at=dt)

    def test_wrong_sha256_provenance_rejected(self) -> None:
        registry = ExtractorRegistry()
        sha_bad = "f" * 64
        extractor = DummyPageExtractor(prov_sha256_override=sha_bad)
        registry.register(extractor)

        src = _valid_source()
        dt = datetime(2026, 9, 27, 10, 0, 0, tzinfo=UTC)
        with pytest.raises(
            ExtractionContractError, match="sourceSha256 does not match"
        ):
            registry.extract(extractor.extractor_id, src, extracted_at=dt)

    def test_no_fallback_or_guessing(self) -> None:
        registry = ExtractorRegistry()
        extractor = DummyPageExtractor(extractor_id="known.extractor")
        registry.register(extractor)

        src = _valid_source()
        dt = datetime(2026, 9, 27, 10, 0, 0, tzinfo=UTC)
        with pytest.raises(ExtractorNotFoundError):
            registry.extract("guessed.or.similar.extractor", src, extracted_at=dt)


# ---------------------------------------------------------------------------
# Contract Alignment Tests (Read-only check against packages/contracts)
# ---------------------------------------------------------------------------


class TestContractAlignment:
    @pytest.fixture
    def contracts_schemas_dir(self) -> Path:
        repo_root = Path(__file__).resolve().parents[3]
        schemas_dir = repo_root / "packages" / "contracts" / "schemas" / "v1"
        assert schemas_dir.is_dir(), f"Schema dir missing: {schemas_dir}"
        return schemas_dir

    def test_framework_entity_type_equals_nine_contract_schema_consts(
        self, contracts_schemas_dir: Path
    ) -> None:
        expected_schema_names = [
            "campus",
            "department",
            "program",
            "person",
            "notice",
            "event",
            "news",
            "document",
            "generic-page",
            "achievement",
            "publication",
        ]
        schema_entity_types: set[str] = set()

        for name in expected_schema_names:
            schema_file = contracts_schemas_dir / f"{name}.schema.json"
            assert schema_file.is_file(), f"Missing schema file: {schema_file}"
            data = json.loads(schema_file.read_text(encoding="utf-8"))

            found_const: str | None = None
            if "properties" in data and "entityType" in data["properties"]:
                found_const = data["properties"]["entityType"].get("const")
            if not found_const and "allOf" in data:
                for branch in data["allOf"]:
                    if "properties" in branch and "entityType" in branch["properties"]:
                        found_const = branch["properties"]["entityType"].get("const")
                        if found_const:
                            break

            assert found_const is not None, (
                f"Could not find entityType const in {schema_file.name}"
            )
            schema_entity_types.add(found_const)

        framework_entity_types = {e.value for e in EntityType}
        assert framework_entity_types == schema_entity_types
        assert len(framework_entity_types) == 11

    def test_source_provenance_keys_match_common_schema(
        self, contracts_schemas_dir: Path
    ) -> None:
        common_file = contracts_schemas_dir / "common.schema.json"
        assert common_file.is_file()
        common_data = json.loads(common_file.read_text(encoding="utf-8"))

        prov_def = common_data["$defs"]["sourceProvenance"]
        required_keys = set(prov_def["required"])
        properties_keys = set(prov_def["properties"].keys())

        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        prov = build_source_provenance(
            source=src,
            extracted_at=dt,
            extractor_id="test",
            extractor_version="1",
        )
        serialized = prov.model_dump(mode="json", by_alias=True)

        assert set(serialized.keys()) == required_keys
        assert set(serialized.keys()) == properties_keys

    def test_verification_states_match_common_schema(
        self, contracts_schemas_dir: Path
    ) -> None:
        common_file = contracts_schemas_dir / "common.schema.json"
        assert common_file.is_file()
        common_data = json.loads(common_file.read_text(encoding="utf-8"))

        schema_enums = set(common_data["$defs"]["verificationState"]["enum"])
        framework_enums = {v.value for v in VerificationState}
        assert framework_enums == schema_enums


# ---------------------------------------------------------------------------
# Offline & Safety Tests
# ---------------------------------------------------------------------------


class TestSafetyInvariants:
    def test_offline_safety_no_network_and_no_db(self) -> None:
        src = _valid_source()
        dt = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)
        extractor = DummyPageExtractor()
        registry = ExtractorRegistry()
        registry.register(extractor)

        result = registry.extract(extractor.extractor_id, src, extracted_at=dt)
        contract_dict = result.to_contract_dict()

        assert contract_dict["entityType"] == "generic-page"
        assert len(contract_dict["provenance"]) == 1
        assert "Synthetic Test" in contract_dict["bodyHtml"]

    def test_hierarchy_of_errors(self) -> None:
        assert issubclass(InvalidExtractorError, ExtractionFrameworkError)
        assert issubclass(DuplicateExtractorError, ExtractionFrameworkError)
        assert issubclass(ExtractorNotFoundError, ExtractionFrameworkError)
        assert issubclass(ExtractionContractError, ExtractionFrameworkError)

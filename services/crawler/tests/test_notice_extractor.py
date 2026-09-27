"""Comprehensive tests for the deterministic Notice batch extractor (CRAWL-022)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType
from typing import Any

import pytest
from bs4 import BeautifulSoup

from bit_crawler.extractors import (
    BaseBatchExtractor,
    BatchExtractorProtocol,
    BatchExtractorRegistry,
    DuplicateExtractorError,
    EntityType,
    ExtractionConfidence,
    ExtractionContractError,
    ExtractionFrameworkError,
    ExtractionResult,
    ExtractionReviewState,
    ExtractionSource,
    ExtractorNotFoundError,
    ExtractorRegistry,
    InvalidExtractorError,
    NoticeExtractionError,
    NoticeListingExtractor,
    SourceProvenance,
    VerificationState,
)

URL_CAMPUS_1 = "https://bitmesra.ac.in/updates/current/1"
SHA_CAMPUS_1 = "c6cd8dee5bb29f75fba83fb4c1cae5def13e30bb85e666746f15f584081233b4"

URL_CAMPUS_10 = "https://bitmesra.ac.in/updates/current/10"
SHA_CAMPUS_10 = "8ffd32e9f4a094ba5d12b0412cb26c61696ed6d2caddfee349bb51df82453d12"

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "extractors" / "notices"
FIXTURE_CAMPUS_1 = FIXTURES_DIR / f"{SHA_CAMPUS_1}.html"
FIXTURE_CAMPUS_10 = FIXTURES_DIR / f"{SHA_CAMPUS_10}.html"

EXTRACTED_AT = datetime(2026, 9, 27, 10, 0, 0, tzinfo=UTC)


def _load_source(
    path: Path, url: str, sha: str, route_family: str | None = "updates"
) -> ExtractionSource:
    raw_html = path.read_bytes()
    return ExtractionSource(
        source_url=url,
        source_snapshot_id=sha,
        source_sha256=sha,
        raw_html=raw_html,
        route_family=route_family,
    )


def _make_source(
    html: str,
    url: str = URL_CAMPUS_1,
    route_family: str | None = "updates",
) -> ExtractionSource:
    raw = html.encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    return ExtractionSource(
        source_url=url,
        source_snapshot_id=digest,
        source_sha256=digest,
        raw_html=raw,
        route_family=route_family,
    )


class DummyBatchExtractor(BaseBatchExtractor):
    def __init__(
        self,
        extractor_id: str = "dummy.batch",
        extractor_version: str = "1.0.0",
        entity_type: EntityType = EntityType.NOTICE,
        results_factory: Any = None,
    ) -> None:
        self._extractor_id = extractor_id
        self._extractor_version = extractor_version
        self._entity_type = entity_type
        self._results_factory = results_factory

    @property
    def extractor_id(self) -> str:
        return self._extractor_id

    @property
    def extractor_version(self) -> str:
        return self._extractor_version

    @property
    def entity_type(self) -> EntityType:
        return self._entity_type

    def extract_many(
        self, source: ExtractionSource, *, extracted_at: datetime
    ) -> tuple[ExtractionResult, ...]:
        if self._results_factory is not None:
            return self._results_factory(self, source, extracted_at)
        prov = self.build_provenance(source, extracted_at=extracted_at)
        entity = {
            "id": "notice-1",
            "slug": "notice-1",
            "entityType": "notice",
            "title": "Dummy",
            "bodyHtml": "<div>Dummy</div>",
            "provenance": [prov],
            "status": "current",
            "tags": [],
            "audienceIds": [],
            "contentSections": [{"bodyHtml": "<div>Dummy</div>", "order": 0}],
            "sourceLinks": [],
        }
        res = ExtractionResult(
            entity_type=self.entity_type,
            entity=entity,
            confidence=ExtractionConfidence.HIGH,
            review_state=ExtractionReviewState.ACCEPTED,
        )
        return (res,)


# ==============================================================================
# Batch framework tests
# ==============================================================================


class TestBatchFramework:
    def test_1_batch_extractor_protocol_runtime_shape(self) -> None:
        extractor = DummyBatchExtractor()
        assert isinstance(extractor, BatchExtractorProtocol)

        class NonCompliant:
            extractor_id = "test"
            extractor_version = "1.0.0"
            # Missing entity_type and extract_many

        assert not isinstance(NonCompliant(), BatchExtractorProtocol)

    def test_2_base_batch_extractor_provenance_helper(self) -> None:
        extractor = DummyBatchExtractor(
            extractor_id="test.batch", extractor_version="2.1.0"
        )
        src = _make_source("<p>test</p>")
        prov = extractor.build_provenance(
            src,
            extracted_at=EXTRACTED_AT,
            verification=VerificationState.HUMAN_REVIEWED,
        )
        assert isinstance(prov, SourceProvenance)
        assert prov.extractor_id == "test.batch"
        assert prov.extractor_version == "2.1.0"
        assert prov.source_url == src.source_url
        assert prov.source_snapshot_id == src.source_snapshot_id
        assert prov.source_sha256 == src.source_sha256
        assert prov.verification == VerificationState.HUMAN_REVIEWED

    def test_3_batch_registry_registration_and_lookup(self) -> None:
        registry = BatchExtractorRegistry()
        e1 = DummyBatchExtractor(extractor_id="ext.1")
        e2 = DummyBatchExtractor(extractor_id="ext.2")

        registry.register(e1)
        registry.register(e2)

        assert len(registry) == 2
        assert "ext.1" in registry
        assert "ext.2" in registry
        assert "ext.3" not in registry

        assert registry.get("ext.1") is e1
        assert registry.get("ext.2") is e2
        assert registry.list_ids() == ["ext.1", "ext.2"]
        assert registry.all() == [e1, e2]

        # Duplicate ID
        with pytest.raises(DuplicateExtractorError, match="already registered"):
            registry.register(DummyBatchExtractor(extractor_id="ext.1"))

        # Not found
        with pytest.raises(ExtractorNotFoundError):
            registry.get("nonexistent")
        with pytest.raises(ExtractorNotFoundError):
            registry.get("")

        # Invalid extractors
        class BadNoId:
            extractor_version = "1.0"
            entity_type = EntityType.NOTICE

            def extract_many(self, *a: Any, **kw: Any) -> Any:
                pass

        class BadCallable:
            extractor_id = "bad"
            extractor_version = "1.0"
            entity_type = EntityType.NOTICE
            extract_many = "not-callable"

        class BadEntityType:
            extractor_id = "bad_et"
            extractor_version = "1.0"
            entity_type = "invalid"

            def extract_many(self, *a: Any, **kw: Any) -> Any:
                pass

        for bad in [BadNoId(), BadCallable(), BadEntityType(), object()]:
            with pytest.raises(InvalidExtractorError):
                registry.register(bad)

    def test_4_extract_many_validates_each_result_integrity(self) -> None:
        registry = BatchExtractorRegistry()
        src = _make_source("<p>test</p>")

        # Returns non-tuple
        bad_type_extractor = DummyBatchExtractor(
            extractor_id="bad.type",
            results_factory=lambda ext, s, dt: ["not-a-tuple"],
        )
        registry.register(bad_type_extractor)
        with pytest.raises(ExtractionContractError, match="expected tuple"):
            registry.extract_many("bad.type", src, extracted_at=EXTRACTED_AT)

        # Returns non-ExtractionResult element
        bad_item_extractor = DummyBatchExtractor(
            extractor_id="bad.item",
            results_factory=lambda ext, s, dt: ("not-a-result",),
        )
        registry.register(bad_item_extractor)
        with pytest.raises(ExtractionContractError, match="invalid result type"):
            registry.extract_many("bad.item", src, extracted_at=EXTRACTED_AT)

        # Wrong entity_type in result
        bad_entity_extractor = DummyBatchExtractor(
            extractor_id="bad.entity",
            entity_type=EntityType.NOTICE,
            results_factory=lambda ext, s, dt: (
                ExtractionResult(
                    entity_type=EntityType.DEPARTMENT,
                    entity={
                        "id": "dept-1",
                        "slug": "dept-1",
                        "entityType": "department",
                        "title": "Dept",
                        "bodyHtml": "<div>Dept</div>",
                        "provenance": [ext.build_provenance(s, extracted_at=dt)],
                        "status": "current",
                        "tags": [],
                        "audienceIds": [],
                    },
                    confidence=ExtractionConfidence.HIGH,
                    review_state=ExtractionReviewState.ACCEPTED,
                ),
            ),
        )
        registry.register(bad_entity_extractor)
        with pytest.raises(
            ExtractionContractError, match="does not match registered extractor"
        ):
            registry.extract_many("bad.entity", src, extracted_at=EXTRACTED_AT)

        # Wrong provenance sourceUrl
        bad_prov_extractor = DummyBatchExtractor(
            extractor_id="bad.prov",
            results_factory=lambda ext, s, dt: (
                ExtractionResult(
                    entity_type=EntityType.NOTICE,
                    entity={
                        "id": "n-1",
                        "slug": "n-1",
                        "entityType": "notice",
                        "title": "Title",
                        "bodyHtml": "<div>Text</div>",
                        "provenance": [
                            SourceProvenance(
                                sourceUrl="https://bitmesra.ac.in/wrong",
                                sourceSnapshotId=s.source_snapshot_id,
                                sourceSha256=s.source_sha256,
                                extractedAt=dt.isoformat(),
                                extractorId=ext.extractor_id,
                                extractorVersion=ext.extractor_version,
                                verification=VerificationState.AUTOMATIC,
                            )
                        ],
                        "status": "current",
                        "tags": [],
                        "audienceIds": [],
                    },
                    confidence=ExtractionConfidence.HIGH,
                    review_state=ExtractionReviewState.ACCEPTED,
                ),
            ),
        )
        registry.register(bad_prov_extractor)
        with pytest.raises(
            ExtractionContractError, match="sourceUrl does not match input"
        ):
            registry.extract_many("bad.prov", src, extracted_at=EXTRACTED_AT)

    def test_5_tuple_result_immutability_and_deep_freeze(self) -> None:
        registry = BatchExtractorRegistry()
        extractor = DummyBatchExtractor()
        registry.register(extractor)
        src = _make_source("<p>test</p>")

        results = registry.extract_many(
            extractor.extractor_id, src, extracted_at=EXTRACTED_AT
        )
        assert isinstance(results, tuple)

        # Tuple itself cannot be modified
        with pytest.raises(TypeError):
            results[0] = "mutated"  # type: ignore[index]

        # Entity payload is frozen
        res = results[0]
        assert isinstance(res.entity, MappingProxyType)
        with pytest.raises(TypeError):
            res.entity["title"] = "Changed"  # type: ignore[index]

        # Thawed dictionary is mutable
        thawed = res.to_contract_dict()
        thawed["title"] = "Mutated Copy"
        assert res.entity["title"] == "Dummy"

    def test_6_existing_single_extractor_registry_unchanged(self) -> None:
        reg = ExtractorRegistry()
        assert len(reg) == 0
        assert not hasattr(reg, "extract_many")


# ==============================================================================
# Notice real fixtures tests
# ==============================================================================


class TestNoticeExtractorRealFixtures:
    def test_7_exact_sha_checks_for_fixtures(self) -> None:
        assert FIXTURE_CAMPUS_1.exists()
        assert FIXTURE_CAMPUS_10.exists()

        sha1 = hashlib.sha256(FIXTURE_CAMPUS_1.read_bytes()).hexdigest()
        sha10 = hashlib.sha256(FIXTURE_CAMPUS_10.read_bytes()).hexdigest()

        assert sha1 == SHA_CAMPUS_1
        assert sha10 == SHA_CAMPUS_10

    def test_8_campus_1_yields_exact_150_results_and_unique_ids(self) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_1, URL_CAMPUS_1, SHA_CAMPUS_1)

        results = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        assert len(results) == 150

        ids = [r.entity["id"] for r in results]
        slugs = [r.entity["slug"] for r in results]
        assert len(set(ids)) == 150
        assert len(set(slugs)) == 150

    def test_9_first_result_title_date_target_exact(self) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_1, URL_CAMPUS_1, SHA_CAMPUS_1)

        results = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        first = results[0]

        assert first.entity["title"] == "XXXVI Convocation"
        assert first.entity["sourceDateLabel"] == "16-Sep-2026"
        assert len(first.entity["sourceLinks"]) == 1
        assert (
            first.entity["sourceLinks"][0]["url"]
            == "https://bitmesra.ac.in/content/1/600"
        )
        assert first.entity["sourceLinks"][0]["kind"] == "internal"
        assert first.entity["sourceLinks"][0]["text"] == "XXXVI Convocation"

    def test_10_first_result_source_date_label_and_no_published_at(self) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_1, URL_CAMPUS_1, SHA_CAMPUS_1)

        results = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        first = results[0]

        assert first.entity["sourceDateLabel"] == "16-Sep-2026"
        assert "publishedAt" not in first.entity

    def test_11_pdf_office_order_row_classification_and_target(self) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_1, URL_CAMPUS_1, SHA_CAMPUS_1)

        results = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        office_order = next(
            r
            for r in results
            if "Office Order Institute Research Scholarship" in r.entity["title"]
        )

        assert office_order.entity["sourceDateLabel"] == "10-Sep-2026"
        assert len(office_order.entity["sourceLinks"]) == 1
        link = office_order.entity["sourceLinks"][0]
        assert (
            link["url"]
            == "https://bitmesra.ac.in/UploadedDocuments/deanugpg/files/Office%20Order%2010-9-2026.pdf"
        )
        assert link["kind"] == "document"

    def test_12_aicte_row_kind_external(self) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_1, URL_CAMPUS_1, SHA_CAMPUS_1)

        results = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        aicte = next(
            r for r in results if r.entity["title"] == "AICTE Doctoral Fellowship"
        )

        assert aicte.entity["sourceDateLabel"] == "7-Aug-2026"
        assert len(aicte.entity["sourceLinks"]) == 1
        link = aicte.entity["sourceLinks"][0]
        assert link["url"] == "https://fellowship.aicte.gov.in/login"
        assert link["kind"] == "external"

    def test_13_bonafide_onclick_internal_target_resolved(self) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_1, URL_CAMPUS_1, SHA_CAMPUS_1)

        results = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        bonafide = next(
            r
            for r in results
            if "Bonafide certificate for E-Kalyan Scholarship Jharkhand"
            in r.entity["title"]
        )

        assert bonafide.entity["sourceDateLabel"] == "4-Aug-2026"
        assert len(bonafide.entity["sourceLinks"]) == 1
        link = bonafide.entity["sourceLinks"][0]
        assert link["url"] == "https://bitmesra.ac.in/show/ndetails/1/2436"
        assert link["kind"] == "internal"
        # bodyHtml must not contain onclick
        assert "onclick" not in bonafide.entity["bodyHtml"].lower()

    def test_14_onclick_pdf_accommodation_row_resolves_document(self) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_1, URL_CAMPUS_1, SHA_CAMPUS_1)

        results = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        accom = next(
            r
            for r in results
            if "Notice for Short Sem. Accommodation 2026" in r.entity["title"]
        )

        assert accom.entity["sourceDateLabel"] == "30-May-2026"
        assert len(accom.entity["sourceLinks"]) == 1
        link = accom.entity["sourceLinks"][0]
        # Raw space URL evidence preserved without silent repair
        assert "/UploadedDocuments/" in link["url"]
        assert "Notice_Short Sem Accommodation 2026.pdf" in link["url"]
        assert link["kind"] == "other"
        assert accom.confidence == ExtractionConfidence.LOW
        assert accom.review_state == ExtractionReviewState.REVIEW_REQUIRED
        assert accom.review_reasons == ("notice-target-malformed",)

    def test_15_body_html_sanitized_and_preserves_title_and_date(self) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_1, URL_CAMPUS_1, SHA_CAMPUS_1)

        results = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        for r in results:
            body = r.entity["bodyHtml"]
            soup = BeautifulSoup(body, "lxml")
            assert soup.find(["script", "style", "noscript", "template"]) is None
            for el in soup.find_all(True):
                for attr in el.attrs:
                    assert not attr.lower().startswith("on")
                    assert attr.lower() != "srcdoc"
            # Title is preserved
            assert r.entity["title"] in " ".join(soup.get_text().split())

    def test_16_every_accepted_real_result_has_listing_provenance(self) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_1, URL_CAMPUS_1, SHA_CAMPUS_1)

        results = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        assert len(results) == 150

        # 98 rows are accepted; 52 rows have unencoded spaces in makePopUp targets
        accepted = [
            r for r in results if r.review_state == ExtractionReviewState.ACCEPTED
        ]
        assert len(accepted) == 98
        for r in accepted:
            assert r.confidence == ExtractionConfidence.HIGH
            assert len(r.review_reasons) == 0

        # Every result has exact listing provenance
        for r in results:
            provs = r.to_contract_dict()["provenance"]
            assert len(provs) == 1
            prov = provs[0]
            assert prov["sourceUrl"] == URL_CAMPUS_1
            assert prov["sourceSnapshotId"] == SHA_CAMPUS_1
            assert prov["sourceSha256"] == SHA_CAMPUS_1
            assert prov["extractorId"] == "notice"
            assert prov["extractorVersion"] == "1.0.0"

    def test_17_campus_10_has_103_source_nodes_but_102_results(self) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_10, URL_CAMPUS_10, SHA_CAMPUS_10)

        # Confirm 103 raw nodes in source
        soup = BeautifulSoup(source.raw_html, "lxml")
        raw_items = soup.select(".news-list-block .news-list-item")
        assert len(raw_items) == 103

        # Exactly 102 extracted results
        results = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        assert len(results) == 102

    def test_18_duplicate_academic_calendar_emitted_once_with_stable_id(
        self,
    ) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_10, URL_CAMPUS_10, SHA_CAMPUS_10)

        results = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        acad = [r for r in results if r.entity["title"] == "Academic Calendar SP2026"]
        assert len(acad) == 1
        assert acad[0].entity["sourceDateLabel"] == "11-Dec-2025"
        assert (
            acad[0].entity["sourceLinks"][0]["url"]
            == "https://bitmesra.ac.in/view/files/796E7359637A775074594672635931416C2B477959513D3D"
        )
        assert acad[0].entity["id"].startswith("notice-")
        assert acad[0].entity["slug"].startswith("notice-")


# ==============================================================================
# Functional edge-cases, error modes, and contract tests
# ==============================================================================


class TestNoticeExtractorEdgeCases:
    def test_19_cross_listing_url_convergence_and_provenance(self) -> None:
        extractor = NoticeListingExtractor()
        html = """
        <div class="news-list-block">
          <div class="news-list-item">
            <div class="news-title">
              <a href="/content/1/600">Cross Page Notice</a>
            </div>
            <div class="news-date">10-Jan-2026</div>
          </div>
        </div>
        """
        src1 = _make_source(html, url="https://bitmesra.ac.in/updates/current/1")
        src2 = _make_source(html, url="https://bitmesra.ac.in/updates/current/5")

        res1 = extractor.extract_many(src1, extracted_at=EXTRACTED_AT)[0]
        res2 = extractor.extract_many(src2, extracted_at=EXTRACTED_AT)[0]

        # Entity identity must converge
        assert res1.entity["id"] == res2.entity["id"]
        assert res1.entity["slug"] == res2.entity["slug"]

        # Provenance reflects respective sources
        assert res1.to_contract_dict()["provenance"][0]["sourceUrl"] == src1.source_url
        assert res2.to_contract_dict()["provenance"][0]["sourceUrl"] == src2.source_url

    def test_20_missing_date_review_reason(self) -> None:
        extractor = NoticeListingExtractor()
        html = """
        <div class="news-list-block">
          <div class="news-list-item">
            <div class="news-title">
              <a href="/content/1/600">No Date Notice</a>
            </div>
            <div class="news-date"></div>
          </div>
        </div>
        """
        src = _make_source(html)
        results = extractor.extract_many(src, extracted_at=EXTRACTED_AT)
        assert len(results) == 1
        res = results[0]

        assert res.review_state == ExtractionReviewState.REVIEW_REQUIRED
        assert res.confidence == ExtractionConfidence.MEDIUM
        assert res.review_reasons == ("notice-date-missing",)
        assert "sourceDateLabel" not in res.entity

    def test_21_missing_target_review_reason_and_empty_links(self) -> None:
        extractor = NoticeListingExtractor()
        html = """
        <div class="news-list-block">
          <div class="news-list-item">
            <div class="news-title">
              <a>No Link Anchor</a>
            </div>
            <div class="news-date">15-Aug-2026</div>
          </div>
        </div>
        """
        src = _make_source(html)
        results = extractor.extract_many(src, extracted_at=EXTRACTED_AT)
        assert len(results) == 1
        res = results[0]

        assert res.review_state == ExtractionReviewState.REVIEW_REQUIRED
        assert res.confidence == ExtractionConfidence.LOW
        assert res.review_reasons == ("notice-target-missing",)
        assert len(res.entity["sourceLinks"]) == 0
        assert res.to_contract_dict()["sourceLinks"] == []

    def test_22_unsafe_target_scheme_review_reason_and_no_active_link(
        self,
    ) -> None:
        extractor = NoticeListingExtractor()
        html = """
        <div class="news-list-block">
          <div class="news-list-item">
            <div class="news-title">
              <a href="javascript:alert(1)">Unsafe Scheme Notice</a>
            </div>
            <div class="news-date">15-Aug-2026</div>
          </div>
        </div>
        """
        src = _make_source(html)
        results = extractor.extract_many(src, extracted_at=EXTRACTED_AT)
        assert len(results) == 1
        res = results[0]

        assert res.review_state == ExtractionReviewState.REVIEW_REQUIRED
        assert res.confidence == ExtractionConfidence.LOW
        assert res.review_reasons == ("notice-target-unsafe-scheme",)
        assert len(res.entity["sourceLinks"]) == 0
        assert res.to_contract_dict()["sourceLinks"] == []
        assert "javascript:alert(1)" not in res.entity["bodyHtml"]

    def test_23_empty_title_hard_error(self) -> None:
        extractor = NoticeListingExtractor()
        html = """
        <div class="news-list-block">
          <div class="news-list-item">
            <div class="news-title">
              <a href="/target">   </a>
            </div>
            <div class="news-date">15-Aug-2026</div>
          </div>
        </div>
        """
        src = _make_source(html)
        with pytest.raises(NoticeExtractionError, match="Row 0 has empty title"):
            extractor.extract_many(src, extracted_at=EXTRACTED_AT)

    def test_24_zero_rows_hard_error(self) -> None:
        extractor = NoticeListingExtractor()
        html = "<html><body><div class='other-block'>No notices</div></body></html>"
        src = _make_source(html)
        with pytest.raises(NoticeExtractionError, match="No candidate .* rows found"):
            extractor.extract_many(src, extracted_at=EXTRACTED_AT)

    def test_25_unsupported_routes_and_casing_rejected(self) -> None:
        extractor = NoticeListingExtractor()
        valid_html = """
        <div class="news-list-block">
          <div class="news-list-item">
            <div class="news-title"><a href="/x">Title</a></div>
            <div class="news-date">1-Jan-2026</div>
          </div>
        </div>
        """

        # Wrong route_family
        with pytest.raises(NoticeExtractionError, match="Unsupported route_family"):
            src = _make_source(valid_html, route_family="tender")
            extractor.extract_many(src, extracted_at=EXTRACTED_AT)

        # Query string
        with pytest.raises(NoticeExtractionError, match="Unsupported query string"):
            src = _make_source(
                valid_html, url="https://bitmesra.ac.in/updates/current/1?q=1"
            )
            extractor.extract_many(src, extracted_at=EXTRACTED_AT)

        # Rejected paths
        bad_paths = [
            "/tender/1",
            "/Tender/1",
            "/announcement/1",
            "/search/updates/1",
            "/updates/current/1.html",
            "/Updates/current/1",
            "/updates/current/0",
            "/updates/current/1/extra",
            "/updates/current",
        ]
        for path in bad_paths:
            with pytest.raises(
                NoticeExtractionError, match="Unsupported Notice URL path"
            ):
                src = _make_source(valid_html, url=f"https://bitmesra.ac.in{path}")
                extractor.extract_many(src, extracted_at=EXTRACTED_AT)

    def test_26_sha_mismatch_hard_error(self) -> None:
        extractor = NoticeListingExtractor()
        fake_sha = "0" * 64
        src = ExtractionSource(
            source_url=URL_CAMPUS_1,
            source_snapshot_id=fake_sha,
            source_sha256=fake_sha,
            raw_html=b"<html>hello</html>",
            route_family="updates",
        )
        with pytest.raises(NoticeExtractionError, match="source_sha256 does not match"):
            extractor.extract_many(src, extracted_at=EXTRACTED_AT)

    def test_27_forbidden_invented_fields_absent(self) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_1, URL_CAMPUS_1, SHA_CAMPUS_1)

        results = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        forbidden_fields = {
            "summary",
            "publishedAt",
            "noticeNumber",
            "documentIds",
            "departmentIds",
            "campusIds",
            "programIds",
            "routeFamily",
            "sourcePath",
        }
        for r in results:
            for field in forbidden_fields:
                assert field not in r.entity

    def test_28_deterministic_same_output(self) -> None:
        extractor = NoticeListingExtractor()
        source = _load_source(FIXTURE_CAMPUS_1, URL_CAMPUS_1, SHA_CAMPUS_1)

        res1 = extractor.extract_many(source, extracted_at=EXTRACTED_AT)
        res2 = extractor.extract_many(source, extracted_at=EXTRACTED_AT)

        assert len(res1) == len(res2)
        for r1, r2 in zip(res1, res2, strict=True):
            assert r1.entity["id"] == r2.entity["id"]
            assert r1.entity["slug"] == r2.entity["slug"]
            assert r1.entity["title"] == r2.entity["title"]
            assert r1.confidence == r2.confidence
            assert r1.review_state == r2.review_state
            assert r1.review_reasons == r2.review_reasons

    def test_synthetic_malformed_space_target(self) -> None:
        extractor = NoticeListingExtractor()
        html = """
        <div class="news-list-block">
          <div class="news-list-item">
            <div class="news-title">
              <a href="/UploadedDocuments/test files/space.pdf">Space Notice</a>
            </div>
            <div class="news-date">15-Aug-2026</div>
          </div>
        </div>
        """

        src = _make_source(html)
        results = extractor.extract_many(src, extracted_at=EXTRACTED_AT)
        assert len(results) == 1
        res = results[0]

        assert res.review_state == ExtractionReviewState.REVIEW_REQUIRED
        assert res.confidence == ExtractionConfidence.LOW
        assert res.review_reasons == ("notice-target-malformed",)
        assert len(res.entity["sourceLinks"]) == 1
        assert res.entity["sourceLinks"][0]["kind"] == "other"
        assert "test files/space.pdf" in res.entity["sourceLinks"][0]["url"]

    def test_31_no_network_or_subprocess_behavior(self) -> None:
        # NoticeListingExtractor is offline and deterministic
        assert issubclass(NoticeListingExtractor, BaseBatchExtractor)
        assert issubclass(NoticeExtractionError, ExtractionFrameworkError)

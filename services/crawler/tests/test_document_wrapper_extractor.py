"""Comprehensive test suite for DocumentWrapperExtractor (CRAWL-024B)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bit_crawler.extractors.document_wrapper import DocumentWrapperExtractor
from bit_crawler.extractors.errors import DocumentWrapperExtractionError
from bit_crawler.extractors.models import (
    EntityType,
    ExtractionConfidence,
    ExtractionReviewState,
    ExtractionSource,
)
from bit_crawler.extractors.registry import ExtractorRegistry

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "extractors" / "document_wrapper"

VIEW_PDF_SHA = "959bf6f52a9faf0a31209621dba8a5e8c60035b184fb44cbce6eba7c067feab8"
TENDER_PDF_SHA = "6968273496bd33b1a8b09ff311f420c431a29ec7fa3b823ecf3774277d4a9959"
TENDER_DOCX_SHA = "a13b401ab7fc8c09a7cf5f0cb8d15fe47d99068fff1c4fe97113f7edb19a64d5"

VIEW_PDF_URL = (
    "https://bitmesra.ac.in/view/files/54655A4A5966506A6765306D634557365678685132513D3D"
)
TENDER_PDF_URL = "https://bitmesra.ac.in/tender/files/1533"
TENDER_DOCX_URL = "https://bitmesra.ac.in/tender/files/1501"

TEST_TIMESTAMP = datetime(2026, 9, 27, 12, 0, 0, tzinfo=UTC)


def _load_fixture(sha: str) -> tuple[bytes, str]:
    path = FIXTURES_DIR / f"{sha}.html"
    raw = path.read_bytes()
    computed_sha = hashlib.sha256(raw).hexdigest()
    assert computed_sha == sha, f"Fixture file SHA mismatch for {sha}"
    return raw, sha


def test_fixture_shas_exact() -> None:
    """Requirement 1: copied fixture SHA256 exact for all 3."""
    for sha in (VIEW_PDF_SHA, TENDER_PDF_SHA, TENDER_DOCX_SHA):
        _load_fixture(sha)


def test_view_pdf_wrapper_extraction() -> None:
    """Requirement 2: view PDF wrapper extraction assertions."""
    raw_html, sha = _load_fixture(VIEW_PDF_SHA)
    source = ExtractionSource(
        source_url=VIEW_PDF_URL,
        source_snapshot_id=f"gate3-{sha[:8]}",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="view",
    )
    extractor = DocumentWrapperExtractor()
    result = extractor.extract(source, extracted_at=TEST_TIMESTAMP)

    assert result.entity_type == EntityType.DOCUMENT
    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED
    assert result.review_reasons == ()

    entity = result.to_contract_dict()
    assert entity["entityType"] == "document"
    assert entity["title"] == (
        "Inauguration Workshop Introduction of IZAR by "
        "(IZAR - Space Technology Astrophysics Club) Date 7th September 2026"
    )
    assert entity["originalUrl"] == (
        "https://bitmesra.ac.in/UploadedDocuments/adminjaipur/NewsUPloaded/"
        "News1afe1f79ebce4037be69c166c5191d5c_IZAR%20Workshop.pdf"
    )
    assert (
        entity["filename"] == "News1afe1f79ebce4037be69c166c5191d5c_IZAR Workshop.pdf"
    )
    assert entity["sourcePageUrls"] == [VIEW_PDF_URL]
    assert entity["status"] == "current"
    assert entity["tags"] == []
    assert entity["audienceIds"] == []

    # Provenance exactness
    prov = entity["provenance"]
    assert len(prov) == 1
    assert prov[0]["sourceUrl"] == VIEW_PDF_URL
    assert prov[0]["sourceSha256"] == sha
    assert prov[0]["extractorId"] == "document-wrapper"
    assert prov[0]["extractorVersion"] == "1.0.0"
    assert prov[0]["verification"] == "automatic"

    # Absent keys check
    for forbidden_key in (
        "bodyHtml",
        "plainText",
        "mimeType",
        "byteSize",
        "sha256",
        "contentSections",
        "sourceLinks",
        "content",
        "publishedDate",
    ):
        assert forbidden_key not in entity


def test_tender_pdf_wrapper_extraction() -> None:
    """Requirement 3: tender PDF wrapper extraction assertions."""
    raw_html, sha = _load_fixture(TENDER_PDF_SHA)
    source = ExtractionSource(
        source_url=TENDER_PDF_URL,
        source_snapshot_id=f"gate3-{sha[:8]}",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="tender",
    )
    extractor = DocumentWrapperExtractor()
    result = extractor.extract(source, extracted_at=TEST_TIMESTAMP)

    assert result.entity_type == EntityType.DOCUMENT
    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED

    entity = result.to_contract_dict()
    assert (
        entity["title"]
        == "Tender No IC/000388 for Supply & Installation of Microplate Analyzer"
    )
    assert entity["originalUrl"] == (
        "https://bitmesra.ac.in/UploadedDocuments/admtequipment/TenderNotice/"
        "RECbcd4cd4f13ff4b7c99d2afebc55d9b8b_STT_IC000388_Microplate_Analyzer_PST.pdf"
    )
    assert entity["filename"] == (
        "RECbcd4cd4f13ff4b7c99d2afebc55d9b8b_STT_IC000388_Microplate_Analyzer_PST.pdf"
    )


def test_tender_docx_wrapper_extraction() -> None:
    """Requirement 4: tender DOCX wrapper proves object type is ignored."""
    raw_html, sha = _load_fixture(TENDER_DOCX_SHA)
    source = ExtractionSource(
        source_url=TENDER_DOCX_URL,
        source_snapshot_id=f"gate3-{sha[:8]}",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="tender",
    )
    extractor = DocumentWrapperExtractor()
    result = extractor.extract(source, extracted_at=TEST_TIMESTAMP)

    assert result.entity_type == EntityType.DOCUMENT
    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED

    entity = result.to_contract_dict()
    assert entity["originalUrl"].endswith(".docx")
    assert entity["originalUrl"] == (
        "https://bitmesra.ac.in/UploadedDocuments/adminpatna/TenderNotice/"
        "REC03830f16d53c4d0cab04ba15ca2e535c_EOI%20for%20General%20Store%20at%20BIT%20Patna.docx"
    )
    assert entity["filename"] == (
        "REC03830f16d53c4d0cab04ba15ca2e535c_EOI for General Store at BIT Patna.docx"
    )
    assert "mimeType" not in entity


@pytest.mark.parametrize(
    "unsupported_url",
    [
        "https://bitmesra.ac.in/Email_Application/index.html",
        "https://bitmesra.ac.in/pas/",
        "https://bitmesra.ac.in/virtual-tour/",
        "https://bitmesra.ac.in/content/1/26",
        "https://bitmesra.ac.in/UploadedDocuments/example.pdf",
        "https://bitmesra.ac.in/view/other/abc",
        "https://bitmesra.ac.in/tender/other/1",
    ],
)
def test_route_rejection(unsupported_url: str) -> None:
    """Requirement 5: unsupported routes are rejected cleanly."""
    extractor = DocumentWrapperExtractor()
    html_data = (
        b"<html><body><object data='/UploadedDocuments/a.pdf'></object></body></html>"
    )
    source = ExtractionSource(
        source_url=unsupported_url,
        source_snapshot_id="test",
        source_sha256="a" * 64,
        raw_html=html_data,
    )
    with pytest.raises(DocumentWrapperExtractionError):
        extractor.extract(source, extracted_at=TEST_TIMESTAMP)


def test_route_family_mismatch_rejection() -> None:
    """Requirement 6: route_family mismatch or case mismatch rejected."""
    raw_html, sha = _load_fixture(VIEW_PDF_SHA)
    extractor = DocumentWrapperExtractor()

    # Mismatch family
    source_mismatch = ExtractionSource(
        source_url=VIEW_PDF_URL,
        source_snapshot_id="test",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="tender",
    )
    with pytest.raises(DocumentWrapperExtractionError, match="Route family mismatch"):
        extractor.extract(source_mismatch, extracted_at=TEST_TIMESTAMP)

    # Case mismatch
    source_case = ExtractionSource(
        source_url=VIEW_PDF_URL,
        source_snapshot_id="test",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="VIEW",
    )
    with pytest.raises(DocumentWrapperExtractionError, match="Route family mismatch"):
        extractor.extract(source_case, extracted_at=TEST_TIMESTAMP)


def test_sha_mismatch_fails_closed() -> None:
    """Requirement 7: SHA mismatch fails closed."""
    raw_html, sha = _load_fixture(VIEW_PDF_SHA)
    wrong_sha = "f" * 64
    source = ExtractionSource(
        source_url=VIEW_PDF_URL,
        source_snapshot_id="test",
        source_sha256=wrong_sha,
        raw_html=raw_html,
        route_family="view",
    )
    extractor = DocumentWrapperExtractor()
    with pytest.raises(DocumentWrapperExtractionError, match="SHA256"):
        extractor.extract(source, extracted_at=TEST_TIMESTAMP)


def test_missing_object_data_hard_error() -> None:
    """Requirement 8: missing object[data] hard error."""
    html = b"<html><head><title>Doc</title></head><body><object></object></body></html>"
    sha = hashlib.sha256(html).hexdigest()
    source = ExtractionSource(
        source_url="https://bitmesra.ac.in/view/files/1234",
        source_snapshot_id="test",
        source_sha256=sha,
        raw_html=html,
        route_family="view",
    )
    extractor = DocumentWrapperExtractor()
    with pytest.raises(
        DocumentWrapperExtractionError, match="Zero valid document targets"
    ):
        extractor.extract(source, extracted_at=TEST_TIMESTAMP)


def test_object_target_not_classified_document_hard_error() -> None:
    """Requirement 9: object target not classified DOCUMENT hard error."""
    html = (
        b"<html><head><title>Doc</title></head>"
        b"<body><object data='/content/1/26'></object></body></html>"
    )
    sha = hashlib.sha256(html).hexdigest()
    source = ExtractionSource(
        source_url="https://bitmesra.ac.in/view/files/1234",
        source_snapshot_id="test",
        source_sha256=sha,
        raw_html=html,
        route_family="view",
    )
    extractor = DocumentWrapperExtractor()
    with pytest.raises(
        DocumentWrapperExtractionError, match="Zero valid document targets"
    ):
        extractor.extract(source, extracted_at=TEST_TIMESTAMP)


def test_two_distinct_document_targets_hard_error() -> None:
    """Requirement 10: two DISTINCT document targets hard error."""
    html = b"""<html><head><title>Two Docs</title></head><body>
    <object data='/UploadedDocuments/a.pdf'></object>
    <object data='/UploadedDocuments/b.pdf'></object>
    </body></html>"""
    sha = hashlib.sha256(html).hexdigest()
    source = ExtractionSource(
        source_url="https://bitmesra.ac.in/view/files/1234",
        source_snapshot_id="test",
        source_sha256=sha,
        raw_html=html,
        route_family="view",
    )
    extractor = DocumentWrapperExtractor()
    with pytest.raises(DocumentWrapperExtractionError, match="Ambiguous wrapper"):
        extractor.extract(source, extracted_at=TEST_TIMESTAMP)


def test_duplicate_identical_targets_allowed() -> None:
    """Requirement 11: duplicate identical object targets allowed."""
    html = b"""<html><head><title>Dup Doc</title></head><body>
    <object data='/UploadedDocuments/a.pdf'></object>
    <object data='/UploadedDocuments/a.pdf'></object>
    </body></html>"""
    sha = hashlib.sha256(html).hexdigest()
    source = ExtractionSource(
        source_url="https://bitmesra.ac.in/view/files/1234",
        source_snapshot_id="test",
        source_sha256=sha,
        raw_html=html,
        route_family="view",
    )
    extractor = DocumentWrapperExtractor()
    result = extractor.extract(source, extracted_at=TEST_TIMESTAMP)
    assert result.confidence == ExtractionConfidence.HIGH
    assert (
        result.entity["originalUrl"] == "https://bitmesra.ac.in/UploadedDocuments/a.pdf"
    )


def test_boilerplate_title_filename_fallback() -> None:
    """Requirement 12: boilerplate title fallback to filename."""
    html = b"""<html><head><title>BIT Mesra | A Deemed University</title></head><body>
    <object data='/UploadedDocuments/report.pdf'></object>
    </body></html>"""
    sha = hashlib.sha256(html).hexdigest()
    source = ExtractionSource(
        source_url="https://bitmesra.ac.in/view/files/1234",
        source_snapshot_id="test",
        source_sha256=sha,
        raw_html=html,
        route_family="view",
    )
    extractor = DocumentWrapperExtractor()
    result = extractor.extract(source, extracted_at=TEST_TIMESTAMP)
    assert result.confidence == ExtractionConfidence.MEDIUM
    assert result.review_state == ExtractionReviewState.REVIEW_REQUIRED
    assert result.review_reasons == ("document-title-fallback-filename",)
    assert result.entity["title"] == "report.pdf"


def test_no_title_empty_filename_hard_error() -> None:
    """Requirement 13: no title + empty/unusable filename => hard error."""
    html = b"""<html><head><title>BIT Mesra | A Deemed University</title></head><body>
    <object data='/UploadedDocuments/'></object>
    </body></html>"""
    sha = hashlib.sha256(html).hexdigest()
    source = ExtractionSource(
        source_url="https://bitmesra.ac.in/view/files/1234",
        source_snapshot_id="test",
        source_sha256=sha,
        raw_html=html,
        route_family="view",
    )
    extractor = DocumentWrapperExtractor()
    with pytest.raises(DocumentWrapperExtractionError):
        extractor.extract(source, extracted_at=TEST_TIMESTAMP)


def test_percent_encoding_and_no_double_encoding() -> None:
    """Test spaces become %20 and no double-encoding."""
    # 1. Literal space in object data
    html_space = b"""<html><head><title>Space Doc</title></head><body>
    <object data='/UploadedDocuments/My File.pdf'></object>
    </body></html>"""
    sha1 = hashlib.sha256(html_space).hexdigest()
    source1 = ExtractionSource(
        source_url="https://bitmesra.ac.in/view/files/1234",
        source_snapshot_id="test",
        source_sha256=sha1,
        raw_html=html_space,
        route_family="view",
    )
    extractor = DocumentWrapperExtractor()
    res1 = extractor.extract(source1, extracted_at=TEST_TIMESTAMP)
    assert (
        res1.entity["originalUrl"]
        == "https://bitmesra.ac.in/UploadedDocuments/My%20File.pdf"
    )
    assert res1.entity["filename"] == "My File.pdf"

    # 2. Already percent-encoded object data (no double-encoding to %2520)
    html_encoded = b"""<html><head><title>Encoded Doc</title></head><body>
    <object data='/UploadedDocuments/My%20File.pdf'></object>
    </body></html>"""
    sha2 = hashlib.sha256(html_encoded).hexdigest()
    source2 = ExtractionSource(
        source_url="https://bitmesra.ac.in/view/files/1234",
        source_snapshot_id="test",
        source_sha256=sha2,
        raw_html=html_encoded,
        route_family="view",
    )
    res2 = extractor.extract(source2, extracted_at=TEST_TIMESTAMP)
    assert (
        res2.entity["originalUrl"]
        == "https://bitmesra.ac.in/UploadedDocuments/My%20File.pdf"
    )
    assert res2.entity["filename"] == "My File.pdf"


def test_deterministic_output() -> None:
    """Requirement 14: deterministic same source + extracted_at identical output."""
    raw_html, sha = _load_fixture(VIEW_PDF_SHA)
    source = ExtractionSource(
        source_url=VIEW_PDF_URL,
        source_snapshot_id="test",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="view",
    )
    extractor = DocumentWrapperExtractor()
    r1 = extractor.extract(source, extracted_at=TEST_TIMESTAMP)
    r2 = extractor.extract(source, extracted_at=TEST_TIMESTAMP)
    assert r1 == r2
    assert r1.entity == r2.entity


def test_identity_depends_on_wrapper_url() -> None:
    """Requirement 15: identity depends on wrapper source URL."""
    raw_html, sha = _load_fixture(VIEW_PDF_SHA)
    source = ExtractionSource(
        source_url=VIEW_PDF_URL,
        source_snapshot_id="test",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="view",
    )
    extractor = DocumentWrapperExtractor()
    result = extractor.extract(source, extracted_at=TEST_TIMESTAMP)
    digest = hashlib.sha256(VIEW_PDF_URL.encode("utf-8")).hexdigest()
    assert result.entity["id"] == f"document-{digest}"
    assert result.entity["slug"] == f"document-{digest[:16]}"


def test_registry_integration_and_deep_immutability() -> None:
    """Requirement 16: registry integration and deep immutability."""
    registry = ExtractorRegistry()
    extractor = DocumentWrapperExtractor()
    registry.register(extractor)
    assert registry.get("document-wrapper") is extractor

    raw_html, sha = _load_fixture(VIEW_PDF_SHA)
    source = ExtractionSource(
        source_url=VIEW_PDF_URL,
        source_snapshot_id="test",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="view",
    )
    result = extractor.extract(source, extracted_at=TEST_TIMESTAMP)

    with pytest.raises(TypeError):
        result.entity["title"] = "Mutated Title"  # type: ignore[index]


def test_contract_shape_no_unsupported_keys() -> None:
    """Requirement 17: Document contract shape has no unsupported keys."""
    raw_html, sha = _load_fixture(VIEW_PDF_SHA)
    source = ExtractionSource(
        source_url=VIEW_PDF_URL,
        source_snapshot_id="test",
        source_sha256=sha,
        raw_html=raw_html,
        route_family="view",
    )
    extractor = DocumentWrapperExtractor()
    result = extractor.extract(source, extracted_at=TEST_TIMESTAMP)
    entity = result.to_contract_dict()
    allowed_keys = {
        "id",
        "slug",
        "entityType",
        "title",
        "provenance",
        "status",
        "tags",
        "audienceIds",
        "originalUrl",
        "sourcePageUrls",
        "filename",
    }
    assert set(entity.keys()).issubset(allowed_keys)

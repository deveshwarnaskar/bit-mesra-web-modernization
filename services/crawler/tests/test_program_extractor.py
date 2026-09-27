"""Focused tests for the deterministic Program detail extractor (CRAWL-023)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bit_crawler.extractors import (
    EntityType,
    ExtractionConfidence,
    ExtractionReviewState,
    ExtractionSource,
    ExtractorRegistry,
    ProgramExtractionError,
    ProgramExtractor,
)

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "extractors" / "program"
UG17_FIXTURE = (
    FIXTURE_DIR
    / "989be680efed815408058cc2145baca234101530b747accca382ca8bad04e150.html"
)
PG107_FIXTURE = (
    FIXTURE_DIR
    / "2ae3d7ac7333a6957b9b9ed2da53f9f5588e40857afa9b89f1c4da62a247db69.html"
)

UG17_URL = "https://bitmesra.ac.in/course/details/1/UG/17"
UG17_SHA = "989be680efed815408058cc2145baca234101530b747accca382ca8bad04e150"

PG107_URL = "https://bitmesra.ac.in/course/details/1/PG/107"
PG107_SHA = "2ae3d7ac7333a6957b9b9ed2da53f9f5588e40857afa9b89f1c4da62a247db69"

EXTRACTED_AT = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)

FORBIDDEN_OPTIONAL_FIELDS = (
    "departmentIds",
    "campusIds",
    "programCode",
    "intake",
    "duration",
    "objectivesHtml",
    "outcomesHtml",
    "summary",
    "degreeLevel",
    "sourcePath",
    "routeFamily",
)

EXACT_ALLOWED_KEYS = frozenset(
    {
        "id",
        "slug",
        "entityType",
        "title",
        "provenance",
        "status",
        "tags",
        "audienceIds",
        "bodyHtml",
        "contentSections",
        "sourceLinks",
    }
)


def _source(
    raw_html: bytes,
    *,
    url: str = UG17_URL,
    route_family: str | None = "course",
    snapshot_id: str | None = None,
    sha256: str | None = None,
) -> ExtractionSource:
    digest = hashlib.sha256(raw_html).hexdigest()
    return ExtractionSource(
        source_url=url,
        route_family=route_family,
        source_snapshot_id=snapshot_id or f"snap-{digest[:16]}",
        source_sha256=sha256 or digest,
        raw_html=raw_html,
    )


# 1. Exact SHA of both copied real fixtures
def test_program_real_fixtures_exact_sha256() -> None:
    assert UG17_FIXTURE.exists(), f"Missing fixture {UG17_FIXTURE}"
    assert PG107_FIXTURE.exists(), f"Missing fixture {PG107_FIXTURE}"
    assert hashlib.sha256(UG17_FIXTURE.read_bytes()).hexdigest() == UG17_SHA
    assert hashlib.sha256(PG107_FIXTURE.read_bytes()).hexdigest() == PG107_SHA


# 2. UG17 Mechanical Engineering fixture extraction
def test_ug17_fixture_extraction() -> None:
    extractor = ProgramExtractor()
    source = _source(
        UG17_FIXTURE.read_bytes(),
        url=UG17_URL,
        route_family="course",
        snapshot_id=UG17_SHA,
        sha256=UG17_SHA,
    )
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert result.entity_type == EntityType.PROGRAM
    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED
    assert result.review_reasons == ()

    entity = result.to_contract_dict()

    # Title
    assert entity["title"] == "B. Tech. in Mechanical Engineering"
    assert entity["entityType"] == "program"
    assert entity["status"] == "current"
    assert entity["tags"] == []
    assert entity["audienceIds"] == []

    # BodyHtml narrative verification (beginning and late narrative)
    body = entity["bodyHtml"]
    assert (
        "The Bachelor in Technology (B.Tech.) in Mechanical Engineering at BIT Mesra "
        "is a four-year programme" in body
    )
    # Late narrative proving no truncation
    assert "tutorial" in body.lower()
    assert "welfare" in body.lower()

    # Auxiliary card content preserved
    assert "Eligibility Criteria" in body
    assert "Important Dates" in body
    assert "Fee Structure" in body

    # Syllabus document labels
    assert "Course Structure and Syllabus (Batch 2021-22)" in body
    assert "Course Structure and Syllabus (Batch 2020-21)" in body
    assert "Course Structure and Syllabus (Batch 2018-19)" in body

    # ContentSections
    sections = entity["contentSections"]
    assert len(sections) == 5  # main narrative + syllabus + 3 cards
    for idx, sec in enumerate(sections):
        assert sec["order"] == idx
        assert isinstance(sec["bodyHtml"], str) and len(sec["bodyHtml"]) > 0
    # Card headings preserved on auxiliary cards
    assert "heading" not in sections[0]
    assert "heading" not in sections[1]
    assert sections[2]["heading"] == "Eligibility Criteria"
    assert sections[3]["heading"] == "Important Dates"
    assert sections[4]["heading"] == "Fee Structure"

    # Exact bodyHtml is newline join of sections bodyHtml
    expected_body = "\n".join(sec["bodyHtml"] for sec in sections)
    assert body == expected_body

    # SourceLinks
    source_links = entity["sourceLinks"]
    assert len(source_links) == 8  # 6 syllabus docs + 2 admission links

    # 6 PDF document links
    doc_links = [item for item in source_links if item["kind"] == "document"]
    assert len(doc_links) == 6
    for doc in doc_links:
        assert doc["url"].endswith(".pdf")
        assert doc["kind"] == "document"
        assert "text" in doc and doc["text"]

    # 2 admission detail links preserved
    admission_links = [
        item for item in source_links if "Show_Admission_Page" in item["url"]
    ]
    assert len(admission_links) == 2
    for adm in admission_links:
        assert adm["kind"] in ("internal", "other")

    # Must NOT include department contact email, send enquiry, quick nav, updates
    all_urls = [item["url"] for item in source_links]
    assert not any("hod.mech@bitmesra.ac.in" in u for u in all_urls)
    assert not any("Send Enquiry" in (item.get("text") or "") for item in source_links)
    assert not any(
        "Our UG Courses" in (item.get("text") or "") for item in source_links
    )
    assert not any(
        "Our PG Courses" in (item.get("text") or "") for item in source_links
    )

    # Provenance exact
    prov = entity["provenance"]
    assert len(prov) == 1
    assert prov[0]["sourceUrl"] == UG17_URL
    assert prov[0]["sourceSnapshotId"] == UG17_SHA
    assert prov[0]["sourceSha256"] == UG17_SHA
    assert prov[0]["extractorId"] == "program"
    assert prov[0]["extractorVersion"] == "1.0.0"
    assert prov[0]["verification"] == "automatic"

    # No invented optional fields
    for field in FORBIDDEN_OPTIONAL_FIELDS:
        assert field not in entity, f"Forbidden field '{field}' was found in entity"


# 3. PG107 M.A. Liberal Arts fixture extraction
def test_pg107_fixture_extraction() -> None:
    extractor = ProgramExtractor()
    source = _source(
        PG107_FIXTURE.read_bytes(),
        url=PG107_URL,
        route_family="course",
        snapshot_id=PG107_SHA,
        sha256=PG107_SHA,
    )
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert result.entity_type == EntityType.PROGRAM
    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED
    assert result.review_reasons == ()

    entity = result.to_contract_dict()
    assert entity["title"] == "M.A. Liberal Arts"

    body = entity["bodyHtml"]
    assert "Programme Objective" in body
    assert "Programme Outcomes" in body
    assert "Total Credits: 80" in body
    assert "Refer to the admission notification." in body

    # Auxiliary cards present: main + 3 cards = 4 sections (syllabus block is absent)
    sections = entity["contentSections"]
    assert len(sections) == 4
    assert sections[1]["heading"] == "Eligibility Criteria"
    assert sections[2]["heading"] == "Important Dates"
    assert sections[3]["heading"] == "Fee Structure"

    # No department contact / current-updates contamination
    assert "Contact Details" not in body
    assert "Quick Navigation" not in body
    assert entity["sourceLinks"] == []

    prov = entity["provenance"]
    assert len(prov) == 1
    assert prov[0]["sourceUrl"] == PG107_URL
    assert prov[0]["sourceSnapshotId"] == PG107_SHA
    assert prov[0]["sourceSha256"] == PG107_SHA
    assert prov[0]["extractorId"] == "program"
    assert prov[0]["extractorVersion"] == "1.0.0"
    assert prov[0]["verification"] == "automatic"

    # Absent syllabus block accepted
    for field in FORBIDDEN_OPTIONAL_FIELDS:
        assert field not in entity


# 4. Route rejection parameterized
@pytest.mark.parametrize(
    "invalid_path",
    [
        "/course/ug/1",
        "/course/pg/1",
        "/edudepartment/course/1/70",
        "/course/details/1/ug/17",
        "/course/details/1/PG/0",
        "/course/details/1/PG/107/extra",
        "/course/details/1/PG/107?q=1",
        "/BIT_Course_Structure_Details/1",
        "/Display_Course_Details_9093KJh/1",
    ],
)
def test_route_rejection_parameterized(invalid_path: str) -> None:
    extractor = ProgramExtractor()
    invalid_url = f"https://bitmesra.ac.in{invalid_path}"
    source = _source(UG17_FIXTURE.read_bytes(), url=invalid_url)
    with pytest.raises(ProgramExtractionError):
        extractor.extract(source, extracted_at=EXTRACTED_AT)


# 5. Route family validation
def test_route_family_mismatch() -> None:
    extractor = ProgramExtractor()
    # Mismatch
    source_mismatch = _source(UG17_FIXTURE.read_bytes(), route_family="edudepartment")
    with pytest.raises(ProgramExtractionError, match="Unsupported route_family"):
        extractor.extract(source_mismatch, extracted_at=EXTRACTED_AT)

    # Casing mismatch
    source_casing = _source(UG17_FIXTURE.read_bytes(), route_family="Course")
    with pytest.raises(ProgramExtractionError, match="Unsupported route_family"):
        extractor.extract(source_casing, extracted_at=EXTRACTED_AT)

    # None route_family is allowed if path is valid
    source_none = _source(UG17_FIXTURE.read_bytes(), route_family=None)
    result = extractor.extract(source_none, extracted_at=EXTRACTED_AT)
    assert result.confidence == ExtractionConfidence.HIGH


# 6. SHA-256 mismatch hard error
def test_sha256_mismatch_hard_error() -> None:
    extractor = ProgramExtractor()
    bad_source = ExtractionSource(
        source_url=UG17_URL,
        route_family="course",
        source_snapshot_id="snap-1",
        source_sha256="0000000000000000000000000000000000000000000000000000000000000000",
        raw_html=UG17_FIXTURE.read_bytes(),
    )
    with pytest.raises(ProgramExtractionError, match="source_sha256 does not match"):
        extractor.extract(bad_source, extracted_at=EXTRACTED_AT)


# 7. Missing main narrative hard error
def test_missing_main_narrative_hard_error() -> None:
    extractor = ProgramExtractor()
    html_without_narrative = (
        b"<html><head><title>Course Details</title></head>"
        b"<body><h1 class='about-desc'>Civil Engineering</h1>"
        b"<div>No details</div></body></html>"
    )
    source = _source(html_without_narrative)
    with pytest.raises(
        ProgramExtractionError, match="Main narrative container.*not found"
    ):
        extractor.extract(source, extracted_at=EXTRACTED_AT)

    # Empty narrative container
    html_empty_narrative = (
        b"<html><head><title>Course Details</title></head>"
        b"<body><h1 class='about-desc'>Civil Engineering</h1>"
        b"<span id='dv_course_details'>   </span></body></html>"
    )
    source_empty = _source(html_empty_narrative)
    with pytest.raises(
        ProgramExtractionError, match="Main narrative container has no visible text"
    ):
        extractor.extract(source_empty, extracted_at=EXTRACTED_AT)


# 8. Missing all title evidence hard error
def test_missing_all_title_evidence_hard_error() -> None:
    extractor = ProgramExtractor()
    html_no_title = (
        b"<html><head><title>Course Details</title></head>"
        b"<body><span id='dv_course_details'>Some narrative</span></body></html>"
    )
    source = _source(html_no_title)
    with pytest.raises(
        ProgramExtractionError, match="Program title could not be derived"
    ):
        extractor.extract(source, extracted_at=EXTRACTED_AT)


# 9. Secondary page-title title fallback path
def test_secondary_page_title_fallback() -> None:
    extractor = ProgramExtractor()
    html_secondary = (
        b"<html><head><title>Course Details</title></head>"
        b"<body><div class='page-title'>Course Details - Chemical Engineering</div>"
        b"<span id='dv_course_details'>Chemical Engineering program overview"
        b"</span></body></html>"
    )
    source = _source(html_secondary)
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert result.confidence == ExtractionConfidence.MEDIUM
    assert result.review_state == ExtractionReviewState.REVIEW_REQUIRED
    assert result.review_reasons == ("program-title-secondary-selector",)
    assert result.entity["title"] == "Chemical Engineering"


# 10. Sanitizer synthetic test removes active tags/attributes/unsafe URL attrs
def test_sanitizer_removes_active_elements_and_preserves_text() -> None:
    extractor = ProgramExtractor()
    html_dirty = (
        b"<html><body>"
        b"<h1 class='about-desc'>Applied Physics</h1>"
        b"<span id='dv_course_details'>"
        b"<p>Safe text</p>"
        b"<script>alert('xss')</script>"
        b"<style>body { color: red; }</style>"
        b"<noscript>Blocked</noscript>"
        b"<template><p>Hidden</p></template>"
        b"<a href='javascript:evil()' onclick='run()' srcdoc='danger'>Click me</a>"
        b"<a href='vbscript:evil()'>VBScript</a>"
        b"<a href='data:text/html;base64,PHNjcmlwdD4='>Data</a>"
        b"<a href='/safe/path.pdf' onclick='log()'>Safe PDF</a>"
        b"</span></body></html>"
    )
    source = _source(html_dirty)
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    body = result.entity["bodyHtml"]
    assert "<script" not in body
    assert "<style" not in body
    assert "<noscript" not in body
    assert "<template" not in body
    assert "onclick" not in body
    assert "srcdoc" not in body
    assert "javascript:evil" not in body
    assert "vbscript:evil" not in body
    assert "data:text/html" not in body
    assert "Safe text" in body
    assert "Safe PDF" in body


# 11. Selected-fragment source link order and kinds deterministic
def test_source_link_order_and_kinds_deterministic() -> None:
    extractor = ProgramExtractor()
    html_links = (
        b"<html><body>"
        b"<h1 class='about-desc'>Computer Science</h1>"
        b"<div class='course-syllabus'><div class='row mt-50 mb-50'>"
        b"<a href='/docs/Syllabus 2024.pdf' title='2024 Syllabus'>Syllabus 2024</a>"
        b"<a href='https://example.com/ref'>External Link</a>"
        b"<a href='/about'>Internal Page</a>"
        b"</div></div>"
        b"<span id='dv_course_details'>Core CS narrative</span>"
        b"<div class='card'><h3 class='acdn-title'>Eligibility Criteria</h3>"
        b"<p>Criteria</p></div>"
        b"<div class='card'><h3 class='acdn-title'>Important Dates</h3>"
        b"<a href='/dates'>Dates Link</a></div>"
        b"</body></html>"
    )
    source = _source(html_links)
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    links = result.entity["sourceLinks"]
    assert len(links) == 4
    # Deterministic order: main (0) -> syllabus (3) -> eligibility (0) -> dates (1)
    assert (
        links[0]["url"].endswith("/docs/Syllabus%202024.pdf")
        or "Syllabus 2024.pdf" in links[0]["url"]
    )
    assert links[0]["kind"] == "document"
    assert links[0]["text"] == "Syllabus 2024"
    assert links[0]["title"] == "2024 Syllabus"

    assert links[1]["url"] == "https://example.com/ref"
    assert links[1]["kind"] == "external"

    assert links[2]["url"] == "https://bitmesra.ac.in/about"
    assert links[2]["kind"] == "internal"

    assert links[3]["url"] == "https://bitmesra.ac.in/dates"
    assert links[3]["kind"] == "internal"


# 12. Identity stable when title/body changes but source URL same
def test_identity_stable_when_content_changes() -> None:
    extractor = ProgramExtractor()
    digest = hashlib.sha256(UG17_URL.encode("utf-8")).hexdigest()
    expected_id = f"program-{digest}"
    expected_slug = f"program-{digest[:16]}"

    source_a = _source(UG17_FIXTURE.read_bytes(), url=UG17_URL)
    result_a = extractor.extract(source_a, extracted_at=EXTRACTED_AT)

    html_alt = (
        b"<html><body><h1 class='about-desc'>Different Title</h1>"
        b"<span id='dv_course_details'>Completely different text</span></body></html>"
    )
    source_b = _source(html_alt, url=UG17_URL)
    result_b = extractor.extract(source_b, extracted_at=EXTRACTED_AT)

    assert result_a.entity["id"] == expected_id
    assert result_a.entity["slug"] == expected_slug
    assert result_b.entity["id"] == expected_id
    assert result_b.entity["slug"] == expected_slug


# 13. Same source + extractedAt deterministic output
def test_same_source_and_timestamp_deterministic_output() -> None:
    extractor = ProgramExtractor()
    source = _source(UG17_FIXTURE.read_bytes())
    res1 = extractor.extract(source, extracted_at=EXTRACTED_AT)
    res2 = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert res1.to_contract_dict() == res2.to_contract_dict()
    assert res1.confidence == res2.confidence
    assert res1.review_state == res2.review_state
    assert res1.review_reasons == res2.review_reasons


# 14. Registry integration and deep immutability
def test_registry_integration_and_deep_immutability() -> None:
    registry = ExtractorRegistry()
    extractor = ProgramExtractor()
    registry.register(extractor)

    assert "program" in registry
    retrieved = registry.get("program")
    assert retrieved is extractor

    source = _source(UG17_FIXTURE.read_bytes())
    result = registry.extract("program", source, extracted_at=EXTRACTED_AT)

    assert result.entity_type == EntityType.PROGRAM
    assert result.confidence == ExtractionConfidence.HIGH

    # Immutability check on result.entity
    with pytest.raises((TypeError, ValueError, AttributeError)):
        result.entity["title"] = "Modified"  # type: ignore[index]

    with pytest.raises((TypeError, ValueError, AttributeError)):
        result.entity["tags"].append("modified")  # type: ignore[attr-defined]


# 15. Exact allowed entity keys; no forbidden keys
def test_exact_allowed_entity_keys() -> None:
    extractor = ProgramExtractor()
    source = _source(UG17_FIXTURE.read_bytes())
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)
    contract_dict = result.to_contract_dict()

    actual_keys = set(contract_dict.keys())
    assert actual_keys == EXACT_ALLOWED_KEYS

    for forbidden in FORBIDDEN_OPTIONAL_FIELDS:
        assert forbidden not in actual_keys


# 16. Pure offline behavior: no network / db / subprocess / auth
def test_no_network_db_subprocess_auth() -> None:
    import bit_crawler.extractors.program as prog_module

    # Check module doesn't import socket, subprocess, sqlite3, requests
    unwanted = {"socket", "subprocess", "sqlite3", "requests"}
    imported_modules = set(dir(prog_module))
    assert not (unwanted & imported_modules)

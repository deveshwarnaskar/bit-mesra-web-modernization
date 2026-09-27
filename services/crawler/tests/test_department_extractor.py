"""Focused tests for the deterministic Department extractor (CRAWL-020)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bit_crawler.extractors import (
    DepartmentExtractionError,
    DepartmentExtractor,
    EntityType,
    ExtractionConfidence,
    ExtractionReviewState,
    ExtractionSource,
    ExtractorRegistry,
)

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "extractors" / "department"
ARCH_FIXTURE = FIXTURE_DIR / "architecture-1-49.html"
CSE_FIXTURE = FIXTURE_DIR / "cse-1-70.html"

ARCH_URL = "https://bitmesra.ac.in/edudepartment/1/49"
ARCH_SHA = "5ca832d0942cb7902aba6ad0b7da1b43e003270f71aaa93a23067b57b0cd1ef3"

CSE_URL = "https://bitmesra.ac.in/edudepartment/1/70"
CSE_SHA = "c52865c9a1a95d218bc541d8bb7f4251e41014524d66d2a8448e6d5254152056"

EXTRACTED_AT = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)


def _source(
    raw_html: bytes,
    *,
    url: str = ARCH_URL,
    route_family: str | None = "edudepartment",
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


# 1. Exact SHA checks for both copied real fixtures
def test_department_real_fixtures_exact_sha256() -> None:
    assert ARCH_FIXTURE.exists(), f"Missing fixture {ARCH_FIXTURE}"
    assert CSE_FIXTURE.exists(), f"Missing fixture {CSE_FIXTURE}"
    assert hashlib.sha256(ARCH_FIXTURE.read_bytes()).hexdigest() == ARCH_SHA
    assert hashlib.sha256(CSE_FIXTURE.read_bytes()).hexdigest() == CSE_SHA


# 2. Architecture real fixture tests
def test_architecture_fixture_extraction() -> None:
    raw = ARCH_FIXTURE.read_bytes()
    source = _source(raw, url=ARCH_URL, snapshot_id=ARCH_SHA, sha256=ARCH_SHA)
    extractor = DepartmentExtractor()

    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED
    assert result.review_reasons == ()
    assert result.entity_type == EntityType.DEPARTMENT

    entity = result.to_contract_dict()
    arch_digest = hashlib.sha256(ARCH_URL.encode("utf-8")).hexdigest()
    assert entity["id"] == f"department-{arch_digest}"
    assert entity["slug"] == f"department-{arch_digest[:16]}"
    assert entity["entityType"] == "department"
    assert entity["title"] == "Architecture and Planning"
    assert entity["status"] == "current"
    assert entity["tags"] == []
    assert entity["audienceIds"] == []

    # Completeness of bodyHtml
    body_html = str(entity["bodyHtml"])
    early_text = (
        "The Department of Architecture &amp; Planning was established "
        "at BIT Mesra in the year 1993"
    )
    assert early_text in body_html
    assert "Vision" in body_html
    assert "Mission" in body_html
    assert "India Today 2026:" in body_html
    assert "pursue higher studies in India and abroad" in body_html
    assert entity["contentSections"] == [{"bodyHtml": body_html, "order": 0}]

    # Contact extraction
    assert entity["contactEmail"] == "hod.arp@bitmesra.ac.in"
    assert entity["contactPhone"] == "0651-2275588"
    assert "0651-2275401" not in entity.get("contactPhone", "")
    assert "Architecture & Planning BIT- Mesra, Ranchi, Jharkhand -835 215" in str(
        entity["location"]
    )

    # No boilerplate/sidebars inside bodyHtml
    assert "Browse More Department" not in body_html
    assert "footer-contact-desc" not in body_html
    assert "sitemap-widget" not in body_html

    # Provenance
    prov = entity["provenance"]
    assert isinstance(prov, list) and len(prov) == 1
    assert prov[0]["sourceUrl"] == ARCH_URL
    assert prov[0]["sourceSnapshotId"] == ARCH_SHA
    assert prov[0]["sourceSha256"] == ARCH_SHA
    assert prov[0]["extractorId"] == "department"
    assert prov[0]["extractorVersion"] == "1.0.0"


# 3. CSE real fixture tests
def test_cse_fixture_extraction() -> None:
    raw = CSE_FIXTURE.read_bytes()
    source = _source(raw, url=CSE_URL, snapshot_id=CSE_SHA, sha256=CSE_SHA)
    extractor = DepartmentExtractor()

    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED
    assert result.review_reasons == ()

    entity = result.to_contract_dict()
    assert entity["title"] == "Computer Science and Engineering"

    body_html = str(entity["bodyHtml"])
    early_cse_text = (
        "The Department of Computer Science &amp; Engineering was established "
        "in the year 1983"
    )
    assert early_cse_text in body_html
    assert "Programmes Offered" in body_html
    assert "Vision" in body_html

    # Contacts
    assert entity["contactEmail"] == "hod.cse@bitmesra.ac.in"
    assert "contactPhone" not in entity
    expected_loc = (
        "Computer Science and Engineering BIT Mesra, Ranchi Jharkhand-835 215"
    )
    assert expected_loc in str(entity["location"])

    # Sidebars not in bodyHtml
    assert "Browse More Department" not in body_html
    assert "footer-contact-desc" not in body_html

    # Provenance
    prov = entity["provenance"]
    assert isinstance(prov, list) and len(prov) == 1
    assert prov[0]["sourceUrl"] == CSE_URL
    assert prov[0]["sourceSnapshotId"] == CSE_SHA
    assert prov[0]["sourceSha256"] == CSE_SHA
    assert prov[0]["extractorId"] == "department"
    assert prov[0]["extractorVersion"] == "1.0.0"


# 4. Route rejection parametrized
@pytest.mark.parametrize(
    "path",
    [
        "/edudept/photo/album/1/505",
        "/edudepartment/content/1/500/651",
        "/edudepartment/facultyList/1/500",
        "/edudepartment/course/1/500",
        "/edudepartment/faq/1/500",
        "/edudepartment/showach/1/500",
        "/department/1/70",
        "/Visit_Department_Page/1/70",
        "/edudepartment/0/49",
        "/edudepartment/1/0",
        "/edudepartment/1/49/extra",
    ],
)
def test_unsupported_routes_rejected(path: str) -> None:
    raw = ARCH_FIXTURE.read_bytes()
    source = _source(raw, url=f"https://bitmesra.ac.in{path}")
    extractor = DepartmentExtractor()
    with pytest.raises(
        DepartmentExtractionError, match="Unsupported Department URL path"
    ):
        extractor.extract(source, extracted_at=EXTRACTED_AT)


# 5. Route family mismatch/casing rejected when provided
@pytest.mark.parametrize(
    "route_family",
    [
        "EduDepartment",
        "edudept",
        "department",
        "content",
        "EDUDEPARTMENT",
    ],
)
def test_route_family_mismatch_rejected(route_family: str) -> None:
    raw = ARCH_FIXTURE.read_bytes()
    source = _source(raw, url=ARCH_URL, route_family=route_family)
    extractor = DepartmentExtractor()
    with pytest.raises(DepartmentExtractionError, match="Unsupported route_family"):
        extractor.extract(source, extracted_at=EXTRACTED_AT)


# 6. SHA mismatch fails closed
def test_sha_mismatch_fails_closed() -> None:
    raw = ARCH_FIXTURE.read_bytes()
    source = _source(raw, url=ARCH_URL, sha256="0" * 64)
    extractor = DepartmentExtractor()
    with pytest.raises(DepartmentExtractionError, match="source_sha256 does not match"):
        extractor.extract(source, extracted_at=EXTRACTED_AT)


# 7. Missing overview fails closed
def test_missing_overview_fails_closed() -> None:
    html = (
        b"<html><head><title>Department of Chemistry</title></head>"
        b"<body><div>No tabs</div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/edudepartment/1/50")
    extractor = DepartmentExtractor()
    with pytest.raises(
        DepartmentExtractionError, match="Department overview container not found"
    ):
        extractor.extract(source, extracted_at=EXTRACTED_AT)


# 8. Missing meaningful title fails closed
def test_missing_meaningful_title_fails_closed() -> None:
    html = (
        b"<html><head><title>BIT Mesra | A Deemed University</title></head><body>"
        b"<div class='course-des-tabs'><div class='tab-content'>"
        b"<p>Overview content</p></div></div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/edudepartment/1/50")
    extractor = DepartmentExtractor()
    with pytest.raises(
        DepartmentExtractionError, match="Department title could not be derived"
    ):
        extractor.extract(source, extracted_at=EXTRACTED_AT)


# 9. Synthetic sanitizer test preserves visible text and removes active content
def test_sanitization_removes_dangerous_content_and_keeps_order() -> None:
    html = (
        b"<html><head><title>Synthetic Dept</title></head><body>"
        b"<div class='course-des-tabs'><div class='tab-content'>"
        b"<p onclick='alert(1)'>Safe paragraph 1</p>"
        b"<script>alert('bad');</script>"
        b"<style>body { color: red; }</style>"
        b"<a href='javascript:alert(2)' title='Dangerous'>Bad Link</a>"
        b"<a href='/valid-link' title='Good'>Good Link</a>"
        b"<iframe srcdoc='<span>evil</span>'></iframe>"
        b"<p>Safe paragraph 2</p>"
        b"</div></div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/edudepartment/1/99")
    extractor = DepartmentExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    body = str(result.entity["bodyHtml"])
    assert "<script" not in body
    assert "<style" not in body
    assert "onclick" not in body
    assert "javascript:" not in body
    assert "srcdoc" not in body
    assert "Safe paragraph 1" in body
    assert "Safe paragraph 2" in body
    assert "Good Link" in body
    assert len(result.entity["sourceLinks"]) == 1
    assert result.entity["sourceLinks"][0]["url"] == "https://bitmesra.ac.in/valid-link"


# 10. Source links are main-overview-only and retain order/kind
def test_source_links_overview_only_and_order() -> None:
    html = (
        b"<html><head><title>Links Dept</title></head><body>"
        b"<nav><a href='/nav-link'>Nav</a></nav>"
        b"<div class='course-des-tabs'><div class='tab-content'>"
        b"<p><a href='/internal-page'>Internal</a></p>"
        b"<p><a href='https://example.com/external'>External</a></p>"
        b"<p><a href='/file.pdf'>Doc</a></p>"
        b"</div></div>"
        b"<footer><a href='/footer-link'>Footer</a></footer>"
        b"</body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/edudepartment/1/99")
    extractor = DepartmentExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    links = result.entity["sourceLinks"]
    assert len(links) == 3
    assert links[0]["url"] == "https://bitmesra.ac.in/internal-page"
    assert links[0]["kind"] == "internal"
    assert links[1]["url"] == "https://example.com/external"
    assert links[1]["kind"] == "external"
    assert links[2]["url"] == "https://bitmesra.ac.in/file.pdf"
    assert links[2]["kind"] == "document"


# 11. Contact extraction uses visible email pre text over differing mailto href
def test_contact_extraction_prefers_visible_text_over_mailto_href() -> None:
    html = (
        b"<html><head><title>Contact Dept</title></head><body>"
        b"<div class='course-des-tabs'><div class='tab-content'>"
        b"<p>Overview</p></div></div>"
        b"<div class='footer-contact-desc'>"
        b"  <div class='contact-inner'>"
        b"    <h4 class='contact-title'>Email Address</h4>"
        b"    <pre class='contact-desc'><a href='mailto:wrong@example.com'>"
        b"hod.real@bitmesra.ac.in</a></pre>"
        b"  </div>"
        b"</div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/edudepartment/1/99")
    extractor = DepartmentExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert result.entity["contactEmail"] == "hod.real@bitmesra.ac.in"


# 12. Blank Phone block omits contactPhone
def test_blank_phone_block_omits_contact_phone() -> None:
    html = (
        b"<html><head><title>Phone Test Dept</title></head><body>"
        b"<div class='course-des-tabs'><div class='tab-content'>"
        b"<p>Overview</p></div></div>"
        b"<div class='footer-contact-desc'>"
        b"  <div class='contact-inner'>"
        b"    <h4 class='contact-title'>Phone Number</h4>"
        b"    <pre class='contact-desc'></pre>"
        b"  </div>"
        b"</div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/edudepartment/1/99")
    extractor = DepartmentExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert "contactPhone" not in result.entity


# 13. No invented relationship/code/head fields
def test_no_invented_relationship_fields() -> None:
    raw = ARCH_FIXTURE.read_bytes()
    source = _source(raw, url=ARCH_URL, sha256=ARCH_SHA)
    extractor = DepartmentExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)
    entity = result.entity

    for forbidden in (
        "campusIds",
        "programIds",
        "personIds",
        "noticeIds",
        "headPersonId",
        "code",
        "summary",
        "plainText",
        "breadcrumbs",
        "routeFamily",
        "sourcePath",
    ):
        assert forbidden not in entity, f"Found forbidden invented key: {forbidden}"

    allowed_keys = {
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
        "contactEmail",
        "contactPhone",
        "location",
    }
    assert set(entity).issubset(allowed_keys)


# 14. Deterministic same source + extracted_at output
def test_deterministic_output() -> None:
    raw = ARCH_FIXTURE.read_bytes()
    source1 = _source(raw, url=ARCH_URL, sha256=ARCH_SHA)
    source2 = _source(raw, url=ARCH_URL, sha256=ARCH_SHA)
    extractor = DepartmentExtractor()

    res1 = extractor.extract(source1, extracted_at=EXTRACTED_AT)
    res2 = extractor.extract(source2, extracted_at=EXTRACTED_AT)

    assert res1.to_contract_dict() == res2.to_contract_dict()
    assert res1.confidence == res2.confidence
    assert res1.review_state == res2.review_state
    assert res1.review_reasons == res2.review_reasons


# 15. Identity stable if title/body changes but source URL same
def test_identity_stable_when_content_changes() -> None:
    html1 = (
        b"<html><head><title>Title 1</title></head><body>"
        b"<div class='course-des-tabs'><div class='tab-content'>"
        b"<p>Content 1</p></div></div></body></html>"
    )
    html2 = (
        b"<html><head><title>Title 2</title></head><body>"
        b"<div class='course-des-tabs'><div class='tab-content'>"
        b"<p>Content 2</p></div></div></body></html>"
    )
    url = "https://bitmesra.ac.in/edudepartment/1/123"
    extractor = DepartmentExtractor()

    res1 = extractor.extract(_source(html1, url=url), extracted_at=EXTRACTED_AT)
    res2 = extractor.extract(_source(html2, url=url), extracted_at=EXTRACTED_AT)

    assert res1.entity["id"] == res2.entity["id"]
    assert res1.entity["slug"] == res2.entity["slug"]


# 16. Registry integration validates provenance and deep immutability
def test_registry_integration() -> None:
    registry = ExtractorRegistry()
    extractor = DepartmentExtractor()
    registry.register(extractor)

    retrieved = registry.get("department")
    assert retrieved is extractor

    raw = ARCH_FIXTURE.read_bytes()
    source = _source(raw, url=ARCH_URL, sha256=ARCH_SHA)
    result = registry.extract("department", source, extracted_at=EXTRACTED_AT)

    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED
    assert result.entity["id"].startswith("department-")


# Secondary selector test
def test_secondary_selector_triggers_review() -> None:
    html = (
        b"<html><head><title>Secondary Dept</title></head><body>"
        b"<div class='col-lg-8 col-md-12 order-md-2'><div class='card-body'>"
        b"<p>Department overview in secondary card-body selector.</p>"
        b"</div></div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/edudepartment/1/88")
    extractor = DepartmentExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert result.confidence == ExtractionConfidence.MEDIUM
    assert result.review_state == ExtractionReviewState.REVIEW_REQUIRED
    assert result.review_reasons == ("department-overview-secondary-selector",)
    assert "secondary card-body selector" in str(result.entity["bodyHtml"])


# Slider title fallback test
def test_slider_title_fallback_when_doc_title_is_boilerplate() -> None:
    html = (
        b"<html><head><title>BIT Mesra | A Deemed University</title></head><body>"
        b"<h1 class='slider-title'>The Department of Mechanical Engineering</h1>"
        b"<div class='course-des-tabs'><div class='tab-content'>"
        b"<p>Mech overview</p></div></div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/edudepartment/1/60")
    extractor = DepartmentExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert result.entity["title"] == "Mechanical Engineering"

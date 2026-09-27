"""Focused tests for the deterministic Person profile extractor (CRAWL-021)."""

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
    ProfileExtractionError,
    ProfileExtractor,
)

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "extractors" / "profile"
ABHIJIT_FIXTURE = FIXTURE_DIR / "abhijit-mustafi.html"
VANDANA_FIXTURE = FIXTURE_DIR / "vandana-bhattacharjee.html"

ABHIJIT_URL = (
    "https://bitmesra.ac.in/Show_profile/"
    "574C6E7930576F55576E38506F4F364646584D536D413D3D"
)
ABHIJIT_SHA = "25d3955d488386e7499b80cf8c1cf79e186dab943c94ce246a5bc9c1e8db543c"

VANDANA_URL = (
    "https://bitmesra.ac.in/Show_profile/"
    "52662B4A32502B424C64483159354C376447397A6E673D3D"
)
VANDANA_SHA = "a946d2a6623538b60bd885f446c198b9ecaa085e8bcdd1a22f240349a05b7061"

EXTRACTED_AT = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)


def _source(
    raw_html: bytes,
    *,
    url: str = ABHIJIT_URL,
    route_family: str | None = "Show_profile",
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


# 1. Exact fixture SHA-256 checks for both captured files
def test_profile_real_fixtures_exact_sha256() -> None:
    assert ABHIJIT_FIXTURE.exists(), f"Missing fixture {ABHIJIT_FIXTURE}"
    assert VANDANA_FIXTURE.exists(), f"Missing fixture {VANDANA_FIXTURE}"
    assert hashlib.sha256(ABHIJIT_FIXTURE.read_bytes()).hexdigest() == ABHIJIT_SHA
    assert hashlib.sha256(VANDANA_FIXTURE.read_bytes()).hexdigest() == VANDANA_SHA


# 2. Abhijit real fixture
def test_abhijit_fixture_extraction() -> None:
    raw = ABHIJIT_FIXTURE.read_bytes()
    source = _source(raw, url=ABHIJIT_URL, snapshot_id=ABHIJIT_SHA, sha256=ABHIJIT_SHA)
    extractor = ProfileExtractor()

    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED
    assert result.review_reasons == ()
    assert result.entity_type == EntityType.PERSON

    entity = result.to_contract_dict()
    digest = hashlib.sha256(ABHIJIT_URL.encode("utf-8")).hexdigest()
    assert entity["id"] == f"person-{digest}"
    assert entity["slug"] == f"person-{digest[:16]}"
    assert entity["entityType"] == "person"
    assert entity["title"] == "Dr. Abhijit Mustafi"
    assert entity["status"] == "current"
    assert entity["tags"] == []
    assert entity["audienceIds"] == []

    # Structured fields
    assert entity["designation"] == "Professor and Head"
    assert entity["joinedDate"] == "1-Aug-2003"
    assert entity["qualifications"] == "Ph.D., MCA"
    assert entity["emailAddresses"] == ["abhijit@bitmesra.ac.in"]
    assert entity["phoneNumbers"] == ["4522"]
    assert "Quarter No. D I/52" in str(entity["officeAddress"])
    assert "BIT Mesra" in str(entity["officeAddress"])
    assert "Ranchi" in str(entity["officeAddress"])
    expected_img_prefix = "https://bitmesra.ac.in/UploadedDocuments/"
    assert str(entity["profileImageUrl"]).startswith(expected_img_prefix)
    assert "Teaching : 19 Years" in str(entity["workExperience"])
    assert "Research : 17 Years" in str(entity["workExperience"])
    assert len(entity["researchAreas"]) == 1
    assert "computer vision" in entity["researchAreas"][0]

    # Full body completeness
    body_html = str(entity["bodyHtml"])
    assert "Dr. Abhijit Mustafi" in body_html
    assert "Sponsored Projects" in body_html
    assert entity["contentSections"] == [{"bodyHtml": body_html, "order": 0}]

    # Provenance
    prov = entity["provenance"]
    assert isinstance(prov, list) and len(prov) == 1
    assert prov[0]["sourceUrl"] == ABHIJIT_URL
    assert prov[0]["sourceSnapshotId"] == ABHIJIT_SHA
    assert prov[0]["sourceSha256"] == ABHIJIT_SHA
    assert prov[0]["extractorId"] == "profile"
    assert prov[0]["extractorVersion"] == "1.0.0"


# 3. Vandana real fixture
def test_vandana_fixture_extraction() -> None:
    raw = VANDANA_FIXTURE.read_bytes()
    source = _source(raw, url=VANDANA_URL, snapshot_id=VANDANA_SHA, sha256=VANDANA_SHA)
    extractor = ProfileExtractor()

    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED
    assert result.review_reasons == ()
    assert result.entity_type == EntityType.PERSON

    entity = result.to_contract_dict()
    assert entity["title"] == "Dr. Vandana Bhattacharjee"
    assert entity["designation"] == "Professor"
    assert entity["joinedDate"] == "10-Jan-2002"
    assert (
        entity["qualifications"]
        == "PhD - JNU , M.Tech.(CS) - JNU and B.Tech(CSE) - BIT Mesra"
    )
    assert entity["emailAddresses"] == ["vbhattacharya@bitmesra.ac.in"]
    assert entity["phoneNumbers"] == ["9431596469"]
    assert entity["officeAddress"] == "Anjali Apartment Lalpur"

    # Completeness of large profile
    body_html = str(entity["bodyHtml"])
    assert "Dr. Vandana Bhattacharjee" in body_html
    assert "Publications" in body_html
    assert "Intellectual Property" in body_html
    assert len(entity["researchAreas"]) == 1
    assert "Machine Learning and its applications" in entity["researchAreas"][0]

    # Provenance
    prov = entity["provenance"]
    assert isinstance(prov, list) and len(prov) == 1
    assert prov[0]["sourceUrl"] == VANDANA_URL
    assert prov[0]["sourceSnapshotId"] == VANDANA_SHA
    assert prov[0]["sourceSha256"] == VANDANA_SHA
    assert prov[0]["extractorId"] == "profile"
    assert prov[0]["extractorVersion"] == "1.0.0"


# 4. Route rejection parametrized
@pytest.mark.parametrize(
    "path",
    [
        "/Show_profile/5th%20International%20Conference%20on%20Computer%20Vision%20and%20Robotics",
        "/Show_profile/2024%20IEEE%2011th%20Power%20India%20International%20Conference%20(PIICON)",
        "/Show_profile/ABC123/extra",
        "/show_profile/ABC123",
        "/edudepartment/facultyList/1/70",
        "/Display_My_Profile_00983KKj893L/x",
        "/Visit_Faculty_Page99856_997/x",
        "/Show_profile/ABC12345DEF?cid=1",
    ],
)
def test_unsupported_routes_rejected(path: str) -> None:
    raw = ABHIJIT_FIXTURE.read_bytes()
    source = _source(raw, url=f"https://bitmesra.ac.in{path}")
    extractor = ProfileExtractor()
    with pytest.raises(
        ProfileExtractionError, match=r"(Unsupported Profile URL|Unsupported query)"
    ):
        extractor.extract(source, extracted_at=EXTRACTED_AT)


# 5. Route family mismatch/casing rejected if supplied
@pytest.mark.parametrize(
    "route_family",
    [
        "show_profile",
        "SHOW_PROFILE",
        "edudepartment",
        "generic_page",
        "Show_Profile",
    ],
)
def test_route_family_mismatch_rejected(route_family: str) -> None:
    raw = ABHIJIT_FIXTURE.read_bytes()
    source = _source(raw, url=ABHIJIT_URL, route_family=route_family)
    extractor = ProfileExtractor()
    with pytest.raises(ProfileExtractionError, match="Unsupported route_family"):
        extractor.extract(source, extracted_at=EXTRACTED_AT)


# 6. SHA mismatch fails closed
def test_sha_mismatch_fails_closed() -> None:
    raw = ABHIJIT_FIXTURE.read_bytes()
    source = _source(raw, url=ABHIJIT_URL, sha256="0" * 64)
    extractor = ProfileExtractor()
    with pytest.raises(ProfileExtractionError, match="source_sha256 does not match"):
        extractor.extract(source, extracted_at=EXTRACTED_AT)


# 7. Missing .stylepanel fails closed
def test_missing_stylepanel_fails_closed() -> None:
    html = (
        b"<html><head><title>Dr. Test</title></head><body>"
        b"<div id='lblname'>Dr. Test</div>"
        b"<div>No stylepanel container</div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/Show_profile/ABC123")
    extractor = ProfileExtractor()
    with pytest.raises(
        ProfileExtractionError,
        match=r"Profile body container \(\.stylepanel\) not found",
    ):
        extractor.extract(source, extracted_at=EXTRACTED_AT)


# 8. Missing both #lblname and meaningful title fails closed
def test_missing_both_name_and_title_fails_closed() -> None:
    html = (
        b"<html><head><title>BIT Mesra | A Deemed University</title></head><body>"
        b"<div class='stylepanel'><p>Some profile text</p></div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/Show_profile/ABC123")
    extractor = ProfileExtractor()
    with pytest.raises(
        ProfileExtractionError, match="Profile title could not be derived"
    ):
        extractor.extract(source, extracted_at=EXTRACTED_AT)


# 9. Name/title mismatch -> exact review reason/medium
def test_name_title_mismatch_triggers_review() -> None:
    html = (
        b"<html><head><title>Dr. Different Title</title></head><body>"
        b"<div class='stylepanel'>"
        b"<span id='lblname'>Dr. Profile Name</span>"
        b"<p>Visible biography</p>"
        b"</div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/Show_profile/ABC123")
    extractor = ProfileExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert result.confidence == ExtractionConfidence.MEDIUM
    assert result.review_state == ExtractionReviewState.REVIEW_REQUIRED
    assert result.review_reasons == ("profile-name-title-mismatch",)
    assert result.entity["title"] == "Dr. Profile Name"


# 10. Sanitizer synthetic test removes active content/attrs, preserves visible text
def test_sanitizer_removes_dangerous_content_and_keeps_order() -> None:
    html = (
        b"<html><head><title>Dr. Sanitizer Test</title></head><body>"
        b"<div class='stylepanel'>"
        b"<span id='lblname'>Dr. Sanitizer Test</span>"
        b"<p onclick='alert(1)'>Safe paragraph 1</p>"
        b"<script>alert('bad');</script>"
        b"<style>body { color: red; }</style>"
        b"<a href='javascript:alert(2)' title='Dangerous'>Bad Link</a>"
        b"<a href='/valid-link' title='Good'>Good Link</a>"
        b"<iframe srcdoc='<span>evil</span>'></iframe>"
        b"<p>Safe paragraph 2</p>"
        b"</div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/Show_profile/ABC123")
    extractor = ProfileExtractor()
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


# 11. Source links only from profile .stylepanel and retains order/kind
def test_source_links_only_from_stylepanel_and_order() -> None:
    html = (
        b"<html><head><title>Dr. Links Test</title></head><body>"
        b"<nav><a href='/nav-link'>Nav Link</a></nav>"
        b"<div class='stylepanel'>"
        b"<span id='lblname'>Dr. Links Test</span>"
        b"<p><a href='/internal-page'>Internal</a></p>"
        b"<p><a href='https://example.com/external'>External</a></p>"
        b"<p><a href='/paper.pdf'>Document</a></p>"
        b"</div>"
        b"<footer><a href='/footer-link'>Footer Link</a></footer>"
        b"</body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/Show_profile/ABC123")
    extractor = ProfileExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    links = result.entity["sourceLinks"]
    assert len(links) == 3
    assert links[0]["url"] == "https://bitmesra.ac.in/internal-page"
    assert links[0]["kind"] == "internal"
    assert links[1]["url"] == "https://example.com/external"
    assert links[1]["kind"] == "external"
    assert links[2]["url"] == "https://bitmesra.ac.in/paper.pdf"
    assert links[2]["kind"] == "document"


# 12. Placeholders "-" omitted from phone/email fields
def test_placeholder_hyphen_omitted_from_phone_and_email() -> None:
    html = (
        b"<html><head><title>Dr. Placeholder</title></head><body>"
        b"<div class='stylepanel'>"
        b"<span id='lblname'>Dr. Placeholder</span>"
        b"<span id='lblemailid'>-</span>"
        b"<span id='lblPhoneOff'>-</span>"
        b"<span id='lblPhoneRes'>-</span>"
        b"<p>Visible profile content</p>"
        b"</div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/Show_profile/ABC123")
    extractor = ProfileExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert "emailAddresses" not in result.entity
    assert "phoneNumbers" not in result.entity


# 13. #lblAddRes never becomes officeAddress/unsupported key
def test_lbladdres_never_becomes_office_address() -> None:
    html = (
        b"<html><head><title>Dr. Address Test</title></head><body>"
        b"<div class='stylepanel'>"
        b"<span id='lblname'>Dr. Address Test</span>"
        b"<span id='lblAddP'>-</span>"
        b"<span id='lblAddRes'>Private Home Address 123</span>"
        b"<p>Visible profile content</p>"
        b"</div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/Show_profile/ABC123")
    extractor = ProfileExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert "officeAddress" not in result.entity
    assert "residenceAddress" not in result.entity
    assert "Private Home Address 123" in str(result.entity["bodyHtml"])


# 14. No departmentIds/campusIds/role/summary/routeFamily/sourcePath emitted
def test_no_forbidden_keys_emitted() -> None:
    raw = ABHIJIT_FIXTURE.read_bytes()
    source = _source(raw, url=ABHIJIT_URL, sha256=ABHIJIT_SHA)
    extractor = ProfileExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)
    entity = result.entity

    forbidden = (
        "role",
        "departmentIds",
        "campusIds",
        "summary",
        "routeFamily",
        "sourcePath",
        "residenceAddress",
        "department",
    )
    for key in forbidden:
        assert key not in entity, f"Forbidden key found in entity: {key}"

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
        "designation",
        "qualifications",
        "joinedDate",
        "workExperience",
        "emailAddresses",
        "phoneNumbers",
        "researchAreas",
        "profileImageUrl",
        "officeAddress",
    }
    assert set(entity).issubset(allowed_keys)


# 15. Deterministic output same source + extracted_at
def test_deterministic_output() -> None:
    raw = ABHIJIT_FIXTURE.read_bytes()
    source1 = _source(raw, url=ABHIJIT_URL, sha256=ABHIJIT_SHA)
    source2 = _source(raw, url=ABHIJIT_URL, sha256=ABHIJIT_SHA)
    extractor = ProfileExtractor()

    res1 = extractor.extract(source1, extracted_at=EXTRACTED_AT)
    res2 = extractor.extract(source2, extracted_at=EXTRACTED_AT)

    assert res1.to_contract_dict() == res2.to_contract_dict()
    assert res1.confidence == res2.confidence
    assert res1.review_state == res2.review_state
    assert res1.review_reasons == res2.review_reasons


# 16. URL identity stable across changed profile title/body
def test_identity_stable_when_content_changes() -> None:
    html1 = (
        b"<html><head><title>Title 1</title></head><body>"
        b"<div class='stylepanel'><span id='lblname'>Name 1</span>"
        b"<p>Content 1</p></div></body></html>"
    )
    html2 = (
        b"<html><head><title>Title 2</title></head><body>"
        b"<div class='stylepanel'><span id='lblname'>Name 2</span>"
        b"<p>Content 2</p></div></body></html>"
    )
    url = "https://bitmesra.ac.in/Show_profile/AABB1122"
    extractor = ProfileExtractor()

    res1 = extractor.extract(_source(html1, url=url), extracted_at=EXTRACTED_AT)
    res2 = extractor.extract(_source(html2, url=url), extracted_at=EXTRACTED_AT)

    assert res1.entity["id"] == res2.entity["id"]
    assert res1.entity["slug"] == res2.entity["slug"]


# 17. Registry integration verifies provenance/deep immutability
def test_registry_integration() -> None:
    registry = ExtractorRegistry()
    extractor = ProfileExtractor()
    registry.register(extractor)

    retrieved = registry.get("profile")
    assert retrieved is extractor

    raw = ABHIJIT_FIXTURE.read_bytes()
    source = _source(raw, url=ABHIJIT_URL, sha256=ABHIJIT_SHA)
    result = registry.extract("profile", source, extracted_at=EXTRACTED_AT)

    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED
    assert result.entity["id"].startswith("person-")
    assert result.entity_type == EntityType.PERSON

    # Explicit mutation assertion: result.entity cannot be modified after extraction
    with pytest.raises(TypeError):
        result.entity["title"] = "Mutated Title"  # type: ignore[index]
    with pytest.raises(TypeError):
        result.entity["newKey"] = "forbidden"  # type: ignore[index]


# 18. Missing #lblname with meaningful title is accepted/high with zero reasons
def test_missing_lblname_with_meaningful_title_is_accepted_high() -> None:
    html = (
        b"<html><head><title>Dr. Title Only</title></head><body>"
        b"<div class='stylepanel'>"
        b"<p>Visible biography without lblname</p>"
        b"</div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/Show_profile/ABC123")
    extractor = ProfileExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert result.confidence == ExtractionConfidence.HIGH
    assert result.review_state == ExtractionReviewState.ACCEPTED
    assert result.review_reasons == ()
    assert result.entity["title"] == "Dr. Title Only"


# 19. Synthetic tests for dangerous/non-web image schemes vs normal relative image
@pytest.mark.parametrize(
    "dangerous_src",
    [
        "javascript:alert(1)",
        "vbscript:msgbox(1)",
        "data:text/html;base64,PHNjcmlwdD4=",
        "file:///etc/passwd",
    ],
)
def test_dangerous_or_non_web_image_sources_not_emitted(dangerous_src: str) -> None:
    html = (
        "<html><head><title>Dr. Image Test</title></head><body>"
        "<div class='stylepanel'>"
        "<span id='lblname'>Dr. Image Test</span>"
        f'<img id="imgFaculty" src="{dangerous_src}" />'
        "<p>Visible profile</p>"
        "</div></body></html>"
    ).encode()
    source = _source(html, url="https://bitmesra.ac.in/Show_profile/ABC123")
    extractor = ProfileExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert "profileImageUrl" not in result.entity


def test_normal_relative_image_source_resolves_cleanly() -> None:
    html = (
        b"<html><head><title>Dr. Safe Image</title></head><body>"
        b"<div class='stylepanel'>"
        b"<span id='lblname'>Dr. Safe Image</span>"
        b'<img id="imgFaculty" src="../UploadedDocuments/user/photo.jpg" />'
        b"<p>Visible profile</p>"
        b"</div></body></html>"
    )
    source = _source(html, url="https://bitmesra.ac.in/Show_profile/ABC123")
    extractor = ProfileExtractor()
    result = extractor.extract(source, extracted_at=EXTRACTED_AT)

    assert (
        result.entity["profileImageUrl"]
        == "https://bitmesra.ac.in/UploadedDocuments/user/photo.jpg"
    )

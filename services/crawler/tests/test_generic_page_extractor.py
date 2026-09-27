"""Focused tests for the deterministic GenericPage extractor (CRAWL-019)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from bit_crawler.extractors import (
    ExtractionConfidence,
    ExtractionReviewState,
    ExtractionSource,
    ExtractorRegistry,
)
from bit_crawler.extractors.errors import GenericPageExtractionError
from bit_crawler.extractors.generic_page import GenericPageExtractor

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "extractors" / "generic_page"
CONTENT_FIXTURE = FIXTURE_DIR / "gate3-content-1-26.html"
OTHER_DEPT_FIXTURE = FIXTURE_DIR / "gate3-other-department-205-650.html"
VISIT_OTHER_DEPT_205_FIXTURE = FIXTURE_DIR / "gate3-visit-other-department-1-205.html"
CONTENT_518_FIXTURE = FIXTURE_DIR / "gate3-content-1-518.html"

CONTENT_URL = "https://bitmesra.ac.in/content/1/26"
CONTENT_SHA = "7c7d4c380b42cace5c5a2a8c5f3e78f2a2205ad844bf93f5c9371790e188ee03"
OTHER_DEPT_URL = "https://bitmesra.ac.in/Other-Department-Pages/content/1/205/650"
OTHER_DEPT_SHA = "4cfa0c7794de2bb377fcc77b3a30e4691e4ebba4cc4ae8867dd2810c63f4b558"
VISIT_OTHER_DEPT_205_URL = "https://bitmesra.ac.in/Visit-Other-Department/1/205"
VISIT_OTHER_DEPT_205_SHA = (
    "b66a69d115f051c64ea8379c3164be76cdb279300ca948d3114751a452c10565"
)
CONTENT_518_URL = "https://bitmesra.ac.in/content/1/518"
CONTENT_518_SHA = "23cbe2c2e9bd4cea69da26ddf545e4e132819c53528b4b1c4958730534d5c0f6"
EXTRACTED_AT = datetime(2026, 9, 27, 0, 0, 0, tzinfo=UTC)


def _source(
    raw_html: bytes,
    *,
    url: str = "https://bitmesra.ac.in/content/1/test",
    route_family: str | None = "content",
    snapshot_id: str | None = None,
    sha256: str | None = None,
) -> ExtractionSource:
    digest = hashlib.sha256(raw_html).hexdigest()
    return ExtractionSource(
        source_url=url,
        source_snapshot_id=snapshot_id or digest,
        source_sha256=sha256 or digest,
        raw_html=raw_html,
        route_family=route_family,
    )


def _extract(source: ExtractionSource):
    return GenericPageExtractor().extract(source, extracted_at=EXTRACTED_AT)


def test_real_fixtures_match_gate3_sha256() -> None:
    assert hashlib.sha256(CONTENT_FIXTURE.read_bytes()).hexdigest() == CONTENT_SHA
    assert hashlib.sha256(OTHER_DEPT_FIXTURE.read_bytes()).hexdigest() == OTHER_DEPT_SHA
    assert (
        hashlib.sha256(VISIT_OTHER_DEPT_205_FIXTURE.read_bytes()).hexdigest()
        == VISIT_OTHER_DEPT_205_SHA
    )
    assert (
        hashlib.sha256(CONTENT_518_FIXTURE.read_bytes()).hexdigest() == CONTENT_518_SHA
    )


def test_real_content_page_is_lossless_and_accepted() -> None:
    source = _source(
        CONTENT_FIXTURE.read_bytes(),
        url=CONTENT_URL,
        route_family="content",
        snapshot_id=CONTENT_SHA,
        sha256=CONTENT_SHA,
    )
    result = _extract(source)
    entity = result.to_contract_dict()

    assert result.confidence is ExtractionConfidence.HIGH
    assert result.review_state is ExtractionReviewState.ACCEPTED
    assert result.review_reasons == ()

    assert entity["title"] == "Undergraduate Programmes"
    assert entity["entityType"] == "generic-page"
    assert entity["routeFamily"] == "content"
    assert entity["sourcePath"] == "/content/1/26"

    beginning = (
        "The undergraduate and Integrated programmes [After Class XII/ equivalent]"
    )
    late = "f) Mechanical Engineering"
    assert beginning in entity["bodyHtml"]
    assert late in entity["bodyHtml"]
    assert beginning in entity["plainText"]
    assert late in entity["plainText"]

    assert entity["breadcrumbs"] == [
        {
            "label": "Home",
            "rawHref": "/1",
            "url": "https://bitmesra.ac.in/1",
        },
        {"label": "Admissions"},
        {"label": "Admission to UG Courses"},
    ]

    provenance = entity["provenance"]
    assert provenance == [
        {
            "sourceUrl": CONTENT_URL,
            "sourceSnapshotId": CONTENT_SHA,
            "sourceSha256": CONTENT_SHA,
            "extractedAt": "2026-09-27T00:00:00+00:00",
            "extractorId": "generic-page",
            "extractorVersion": "1.0.0",
            "verification": "automatic",
        }
    ]
    assert entity["contentSections"][0]["bodyHtml"] == entity["bodyHtml"]
    assert entity["contentSections"][0]["order"] == 0
    assert all(
        link["url"] != "https://erpportal.bitmesra.ac.in"
        for link in entity["sourceLinks"]
    )


def test_real_placeholder_page_is_preserved_and_review_required() -> None:
    source = _source(
        OTHER_DEPT_FIXTURE.read_bytes(),
        url=OTHER_DEPT_URL,
        route_family="Other-Department-Pages",
        snapshot_id=OTHER_DEPT_SHA,
        sha256=OTHER_DEPT_SHA,
    )
    result = _extract(source)
    entity = result.to_contract_dict()

    assert entity["title"] == "Academic collaborations"
    assert [crumb["label"] for crumb in entity["breadcrumbs"]] == [
        "Academic Programmes",
        "Academic collaborations",
    ]
    assert "There is no published content" in entity["bodyHtml"]
    assert entity["plainText"] == "There is no published content"
    assert result.confidence is ExtractionConfidence.LOW
    assert result.review_state is ExtractionReviewState.REVIEW_REQUIRED
    assert result.review_reasons == ("source-placeholder-no-published-content",)


def test_source_links_preserve_order_and_classify_kinds() -> None:
    html = b"""<!doctype html><html><head><title>Links</title></head><body>
    <div id="x_lblPublishedContent">
      <a href="/content/1/2">Internal</a>
      <a href="https://example.com/x">External</a>
      <a href="/UploadedDocuments/example.pdf">Document</a>
      <a href="/images/example.png">Asset</a>
      <a href="mailto:office@example.com" title="Mail office">Mail</a>
    </div></body></html>"""
    entity = _extract(_source(html)).to_contract_dict()

    assert [item["kind"] for item in entity["sourceLinks"]] == [
        "internal",
        "external",
        "document",
        "asset",
        "other",
    ]
    assert [item.get("text") for item in entity["sourceLinks"]] == [
        "Internal",
        "External",
        "Document",
        "Asset",
        "Mail",
    ]
    assert entity["sourceLinks"][-1]["title"] == "Mail office"


def test_sanitizer_removes_active_content_without_rewriting_visible_text() -> None:
    html = b"""<!doctype html><html><head><title>Safe body</title></head><body>
    <div id="x_lblPublishedContent" onclick="evil()">
      <p onmouseover="evil()">Visible institutional text</p>
      <script>alert("evil")</script>
      <style>.x{display:none}</style>
      <noscript>noscript hidden</noscript>
      <template>template hidden</template>
      <iframe srcdoc="<script>evil()</script>"></iframe>
      <a href="javascript:evil()" onfocus="evil()">Danger</a>
      <img src="vbscript:evil()" onload="evil()">
      <form action="data:text/html,<script>evil()</script>">Form text</form>
    </div></body></html>"""
    entity = _extract(_source(html)).to_contract_dict()
    body = entity["bodyHtml"]

    assert "Visible institutional text" in body
    assert "Form text" in body
    for forbidden in (
        "<script",
        "<style",
        "<noscript",
        "<template",
        "onclick=",
        "onmouseover=",
        "onfocus=",
        "onload=",
        "srcdoc=",
        "javascript:",
        "vbscript:",
        "data:text/html",
    ):
        assert forbidden not in body.lower()
    assert "Visible institutional text" in entity["plainText"]


def test_body_fallback_requires_review() -> None:
    html = b"""<html><head><title>Fallback Page</title></head>
    <body><p>Fallback body evidence</p></body></html>"""
    result = _extract(_source(html))
    assert result.confidence is ExtractionConfidence.LOW
    assert result.review_state is ExtractionReviewState.REVIEW_REQUIRED
    assert result.review_reasons == ("main-content-fallback",)
    assert "Fallback body evidence" in result.to_contract_dict()["plainText"]


def test_missing_breadcrumbs_are_omitted_not_fabricated() -> None:
    html = b"""<html><head><title>Meaningful Page</title></head><body>
    <div id="x_lblPublishedContent"><p>Source body</p></div>
    </body></html>"""
    result = _extract(_source(html))
    entity = result.to_contract_dict()
    assert result.review_state is ExtractionReviewState.ACCEPTED
    assert "breadcrumbs" not in entity


def test_boilerplate_title_without_other_title_evidence_uses_source_url() -> None:
    html = b"""<html><head><title>BIT Mesra | A Deemed University</title></head>
    <body><div id="x_lblPublishedContent"><p>Source body</p></div></body></html>"""
    source = _source(html, url="https://bitmesra.ac.in/content/1/no-title")
    result = _extract(source)
    entity = result.to_contract_dict()

    assert entity["title"] == source.source_url
    assert result.confidence is ExtractionConfidence.LOW
    assert result.review_state is ExtractionReviewState.REVIEW_REQUIRED
    assert result.review_reasons == ("title-fallback-source-url",)


def test_sha_mismatch_fails_closed() -> None:
    html = b"""<html><head><title>Hash</title></head><body>
    <div id="x_lblPublishedContent">Body</div></body></html>"""
    source = _source(html, sha256="0" * 64)
    with pytest.raises(GenericPageExtractionError, match="source_sha256"):
        _extract(source)


def test_non_visible_selected_content_fails_closed() -> None:
    html = b"""<html><head><title>Empty</title></head><body>
    <div id="x_lblPublishedContent"><script>alert(1)</script></div>
    </body></html>"""
    with pytest.raises(GenericPageExtractionError, match="no visible text"):
        _extract(_source(html))


def test_extraction_is_deterministic_for_same_source_and_time() -> None:
    raw = CONTENT_FIXTURE.read_bytes()
    source = _source(
        raw,
        url=CONTENT_URL,
        route_family="content",
        snapshot_id=CONTENT_SHA,
        sha256=CONTENT_SHA,
    )
    first = _extract(source).to_contract_dict()
    second = _extract(source).to_contract_dict()
    assert first == second


def test_registry_integration_and_result_immutability() -> None:
    raw = CONTENT_FIXTURE.read_bytes()
    source = _source(
        raw,
        url=CONTENT_URL,
        route_family="content",
        snapshot_id=CONTENT_SHA,
        sha256=CONTENT_SHA,
    )
    registry = ExtractorRegistry()
    extractor = GenericPageExtractor()
    registry.register(extractor)

    result = registry.extract(
        "generic-page",
        source,
        extracted_at=EXTRACTED_AT,
    )
    assert result.entity["title"] == "Undergraduate Programmes"
    with pytest.raises((TypeError, AttributeError)):
        result.entity["title"] = "mutated"  # type: ignore[index]


def test_entity_contract_shape_contains_no_invented_keys() -> None:
    raw = CONTENT_FIXTURE.read_bytes()
    source = _source(
        raw,
        url=CONTENT_URL,
        route_family="content",
        snapshot_id=CONTENT_SHA,
        sha256=CONTENT_SHA,
    )
    entity = _extract(source).to_contract_dict()

    expected = {
        "id",
        "slug",
        "entityType",
        "title",
        "provenance",
        "status",
        "tags",
        "audienceIds",
        "bodyHtml",
        "plainText",
        "contentSections",
        "sourceLinks",
        "breadcrumbs",
        "routeFamily",
        "sourcePath",
    }
    assert set(entity) == expected
    assert entity["tags"] == []
    assert entity["audienceIds"] == []


def test_identity_is_stable_and_title_independent() -> None:
    first_html = b"""<html><head><title>First</title></head><body>
    <div id="x_lblPublishedContent">Body A</div></body></html>"""
    second_html = b"""<html><head><title>Changed title</title></head><body>
    <div id="x_lblPublishedContent">Body B</div></body></html>"""
    url = "https://bitmesra.ac.in/content/1/stable"
    first = _extract(_source(first_html, url=url)).to_contract_dict()
    second = _extract(_source(second_html, url=url)).to_contract_dict()

    assert first["id"] == second["id"]
    assert first["slug"] == second["slug"]
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
    assert first["id"] == f"generic-page-{digest}"
    assert first["slug"] == f"generic-page-{digest[:16]}"


@pytest.mark.parametrize(
    ("html", "expected_reason_order"),
    [
        (
            b"""<html><head><title>BIT Mesra | A Deemed University</title></head>
            <body><p>Fallback evidence</p></body></html>""",
            ("main-content-fallback", "title-fallback-source-url"),
        ),
    ],
)
def test_multiple_review_reasons_have_stable_order(
    html: bytes, expected_reason_order: tuple[str, ...]
) -> None:
    result = _extract(_source(html))
    assert result.review_reasons == expected_reason_order


def test_real_later_selector_recovery_fixture() -> None:
    raw = VISIT_OTHER_DEPT_205_FIXTURE.read_bytes()
    source = _source(
        raw,
        url=VISIT_OTHER_DEPT_205_URL,
        route_family="Visit-Other-Department",
        snapshot_id=VISIT_OTHER_DEPT_205_SHA,
        sha256=VISIT_OTHER_DEPT_205_SHA,
    )
    result = _extract(source)
    entity = result.to_contract_dict()

    assert entity["title"] == "Academic Programmes"
    assert "Dean of Undergraduate Studies (Dean UGS)" in entity["plainText"]
    assert "Dean of Undergraduate Studies (Dean UGS)" in entity["bodyHtml"]
    assert result.confidence is ExtractionConfidence.MEDIUM
    assert result.review_state is ExtractionReviewState.ACCEPTED
    assert "main-content-fallback" not in result.review_reasons
    assert entity["provenance"][0]["sourceSnapshotId"] == VISIT_OTHER_DEPT_205_SHA
    assert entity["provenance"][0]["sourceUrl"] == VISIT_OTHER_DEPT_205_URL


def test_real_body_fallback_recovery_fixture() -> None:
    raw = CONTENT_518_FIXTURE.read_bytes()
    source = _source(
        raw,
        url=CONTENT_518_URL,
        route_family="content",
        snapshot_id=CONTENT_518_SHA,
        sha256=CONTENT_518_SHA,
    )
    result = _extract(source)
    entity = result.to_contract_dict()

    assert result.confidence is ExtractionConfidence.LOW
    assert result.review_state is ExtractionReviewState.REVIEW_REQUIRED
    assert "main-content-fallback" in result.review_reasons
    assert "title-fallback-source-url" in result.review_reasons
    assert entity["title"] == CONTENT_518_URL
    assert len(entity["plainText"]) > 0
    assert entity["provenance"][0]["sourceSnapshotId"] == CONTENT_518_SHA
    assert entity["provenance"][0]["sourceUrl"] == CONTENT_518_URL


def test_first_selector_active_tags_only_is_skipped_for_second() -> None:
    html = b"""<html><head><title>Synthetic Second</title></head><body>
    <div id="x_lblPublishedContent"><script>alert(1)</script><style>.x{}</style></div>
    <div class="tab-content card"><p>Second selector content phrase</p></div>
    </body></html>"""
    result = _extract(_source(html))
    entity = result.to_contract_dict()

    assert "Second selector content phrase" in entity["plainText"]
    assert result.confidence is ExtractionConfidence.MEDIUM
    assert result.review_state is ExtractionReviewState.ACCEPTED
    assert "main-content-fallback" not in result.review_reasons


def test_first_selector_whitespace_only_is_skipped() -> None:
    html = b"""<html><head><title>Synthetic Whitespace</title></head><body>
    <div id="x_lblPublishedContent">   \n\t  </div>
    <main><p>Main element content phrase</p></main>
    </body></html>"""
    result = _extract(_source(html))
    entity = result.to_contract_dict()

    assert "Main element content phrase" in entity["plainText"]
    assert result.confidence is ExtractionConfidence.MEDIUM
    assert result.review_state is ExtractionReviewState.ACCEPTED
    assert "main-content-fallback" not in result.review_reasons


def test_all_explicit_selectors_empty_uses_body_fallback_with_review() -> None:
    html = b"""<html><head><title>Synthetic Body Fallback</title></head><body>
    <div id="x_lblPublishedContent"></div>
    <main></main>
    <article></article>
    <p>Body fallback source phrase</p>
    </body></html>"""
    result = _extract(_source(html))
    entity = result.to_contract_dict()

    assert "Body fallback source phrase" in entity["plainText"]
    assert result.confidence is ExtractionConfidence.LOW
    assert result.review_state is ExtractionReviewState.REVIEW_REQUIRED
    assert "main-content-fallback" in result.review_reasons

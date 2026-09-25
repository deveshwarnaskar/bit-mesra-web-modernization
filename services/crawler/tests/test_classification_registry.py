"""Unit tests for deterministic offline URL classification registry (CRAWL-014).

Covers:
A. Template junk candidate detection and safety precedence
B. Case-sensitive route family preservation and unknown family handling
C. Compatibility with CRAWL-007 scope evaluation
D. Model immutability, purity, and zero DB/network/scheduler dependencies
"""

from __future__ import annotations

import socket
import sys
from dataclasses import FrozenInstanceError, is_dataclass

import pytest

from bit_crawler.classification import (
    KNOWN_ROUTE_FAMILIES,
    TEMPLATE_JUNK_FILENAMES,
    ClassificationDecision,
    classify_url,
)
from bit_crawler.normalization import normalize_url
from bit_crawler.registry.enums import UrlClassification
from bit_crawler.scope.policy import evaluate_scope

# ---------------------------------------------------------------------------
# Section A: Template Junk Quarantine Tests (MASTER_SPEC 11.9)
# ---------------------------------------------------------------------------


def test_template_junk_registry_exact_count() -> None:
    """MASTER_SPEC 11.9 specifies exactly 19 evidence template filenames."""
    assert len(TEMPLATE_JUNK_FILENAMES) == 19


@pytest.mark.parametrize("filename", sorted(TEMPLATE_JUNK_FILENAMES))
def test_all_19_template_junk_filenames_classified_as_candidates(
    filename: str,
) -> None:
    """1. All 19 exact template filenames classify as candidates on internal host."""
    raw = f"https://bitmesra.ac.in/{filename}"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.LEGACY_TEMPLATE_JUNK_CANDIDATE
    assert decision.is_template_junk_candidate is True
    assert decision.content_type_hint == "page"
    assert "legacy_template_junk_candidate" in decision.reasons
    assert "allowed_internal_page" in decision.reasons


def test_nested_template_junk_candidate() -> None:
    """2. Nested path ending in a template filename classifies as candidate."""
    raw = "https://bitmesra.ac.in/foo/bar/shop.html"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.LEGACY_TEMPLATE_JUNK_CANDIDATE
    assert decision.is_template_junk_candidate is True
    assert decision.route_family == "foo"
    assert decision.known_route_family is False
    assert decision.content_type_hint == "page"
    assert "legacy_template_junk_candidate" in decision.reasons


def test_substring_not_template_junk_candidate() -> None:
    """3. Substring matching is forbidden; /myshop.html must not match shop.html."""
    raw = "https://bitmesra.ac.in/myshop.html"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.PAGE
    assert decision.is_template_junk_candidate is False
    assert "legacy_template_junk_candidate" not in decision.reasons


def test_casing_mismatch_not_template_junk_candidate() -> None:
    """4. Case mismatch (/Shop.html) must not match shop.html."""
    raw = "https://bitmesra.ac.in/Shop.html"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.PAGE
    assert decision.is_template_junk_candidate is False
    assert "legacy_template_junk_candidate" not in decision.reasons


def test_template_junk_with_query_and_fragment() -> None:
    """5. Query strings/fragments do not alter final path segment candidate matching."""
    raw = "https://bitmesra.ac.in/shop.html?x=1&category=test#section"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.LEGACY_TEMPLATE_JUNK_CANDIDATE
    assert decision.is_template_junk_candidate is True
    assert (
        decision.normalized_url == "https://bitmesra.ac.in/shop.html?x=1&category=test"
    )


def test_protected_service_overrides_template_junk() -> None:
    """6. Protected /login/shop.html strictly remains PROTECTED_SERVICE."""
    raw = "https://bitmesra.ac.in/login/shop.html"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.PROTECTED_SERVICE
    assert decision.is_template_junk_candidate is False
    assert decision.route_family is None
    assert decision.known_route_family is False
    assert decision.content_type_hint is None
    assert "protected_service" in decision.reasons


def test_external_reference_overrides_template_junk() -> None:
    """7. External host https://example.com/shop.html remains EXTERNAL_REFERENCE."""
    raw = "https://example.com/shop.html"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.EXTERNAL_REFERENCE
    assert decision.is_template_junk_candidate is False
    assert decision.route_family is None
    assert decision.known_route_family is False
    assert decision.content_type_hint is None


def test_external_service_overrides_template_junk() -> None:
    """8. Recognized external service ending shop.html remains EXTERNAL_SERVICE."""
    raw = "https://youtube.com/shop.html"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.EXTERNAL_SERVICE
    assert decision.is_template_junk_candidate is False
    assert decision.route_family is None
    assert decision.known_route_family is False
    assert decision.content_type_hint is None


def test_document_overrides_template_junk() -> None:
    """9. Document extension precedence strictly overrides template junk."""
    raw = "https://bitmesra.ac.in/docs/shop.html.pdf"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.DOCUMENT
    assert decision.is_template_junk_candidate is False
    assert decision.content_type_hint == "document"
    assert decision.route_family is None


def test_template_junk_evidence_reasons_stable() -> None:
    """10. Reasons tuple contains stable legacy_template_junk_candidate."""
    raw = "https://bitmesra.ac.in/cart.html"
    decision = classify_url(raw)

    assert decision.reasons == (
        "allowed_internal_page",
        "legacy_template_junk_candidate",
    )


# ---------------------------------------------------------------------------
# Section B: Route Family Case Sensitivity Tests (MASTER_SPEC 11.10)
# ---------------------------------------------------------------------------


def test_known_route_families_registry_count() -> None:
    """MASTER_SPEC 11.10 lists 25 distinct route families."""
    assert len(KNOWN_ROUTE_FAMILIES) == 25


@pytest.mark.parametrize(
    ("url", "expected_family", "expected_known"),
    [
        ("https://bitmesra.ac.in/show/foo/bar", "show", True),
        ("https://bitmesra.ac.in/Show/foo/bar", "Show", True),
        ("https://bitmesra.ac.in/content/123", "content", True),
        ("https://bitmesra.ac.in/Content/123", "Content", True),
        (
            "https://bitmesra.ac.in/Other-Department-Pages/ece",
            "Other-Department-Pages",
            True,
        ),
        (
            "https://bitmesra.ac.in/Other_Department_Pages/ece",
            "Other_Department_Pages",
            True,
        ),
        ("https://bitmesra.ac.in/Show_Events/annual", "Show_Events", True),
        ("https://bitmesra.ac.in/Show_profile/faculty", "Show_profile", True),
        (
            "https://bitmesra.ac.in/Visit-Other-Department/me",
            "Visit-Other-Department",
            True,
        ),
        ("https://bitmesra.ac.in/edudepartment/cse", "edudepartment", True),
        ("https://bitmesra.ac.in/Show_edu_news/item1", "Show_edu_news", True),
        (
            "https://bitmesra.ac.in/Show_Brochure_Details/b1",
            "Show_Brochure_Details",
            True,
        ),
    ],
)
def test_route_family_casing_preserved_and_matched(
    url: str,
    expected_family: str,
    expected_known: bool,
) -> None:
    """11-17. Route families preserve exact casing and are distinguished."""
    decision = classify_url(url)
    assert decision.route_family == expected_family
    assert decision.known_route_family is expected_known
    assert decision.classification == UrlClassification.PAGE


def test_route_family_casing_distinctness() -> None:
    """Verify case variants are distinct entries in KNOWN_ROUTE_FAMILIES."""
    assert "show" in KNOWN_ROUTE_FAMILIES
    assert "Show" in KNOWN_ROUTE_FAMILIES
    assert "show" != "Show"

    assert "content" in KNOWN_ROUTE_FAMILIES
    assert "Content" in KNOWN_ROUTE_FAMILIES
    assert "content" != "Content"

    assert "Other-Department-Pages" in KNOWN_ROUTE_FAMILIES
    assert "Other_Department_Pages" in KNOWN_ROUTE_FAMILIES
    assert "Other-Department-Pages" != "Other_Department_Pages"


def test_unknown_route_family_preserved_without_coercion() -> None:
    """18. Unknown /SomethingNew/... is preserved with known_route_family=False."""
    raw = "https://bitmesra.ac.in/SomethingNew/path/detail"
    decision = classify_url(raw)

    assert decision.route_family == "SomethingNew"
    assert decision.known_route_family is False
    assert decision.classification == UrlClassification.PAGE


def test_root_path_route_family_is_none() -> None:
    """19. Root path '/' has route_family=None and known_route_family=False."""
    decision_slash = classify_url("https://bitmesra.ac.in/")
    assert decision_slash.route_family is None
    assert decision_slash.known_route_family is False
    assert decision_slash.classification == UrlClassification.PAGE

    decision_bare = classify_url("https://bitmesra.ac.in")
    assert decision_bare.route_family is None
    assert decision_bare.known_route_family is False
    assert decision_bare.classification == UrlClassification.PAGE


def test_repeated_slashes_and_path_oddities_preserved() -> None:
    """20. Path oddities follow existing normalized URL evidence."""
    raw = "https://bitmesra.ac.in///show///foo"
    decision = classify_url(raw)

    assert decision.route_family == "show"
    assert decision.known_route_family is True
    assert decision.normalized_url == "https://bitmesra.ac.in///show///foo"


# ---------------------------------------------------------------------------
# Section C: Existing Scope Compatibility Tests (CRAWL-007)
# ---------------------------------------------------------------------------


def test_pdf_classified_as_document() -> None:
    """21. PDF classifies as DOCUMENT with content_type_hint='document'."""
    raw = "https://bitmesra.ac.in/content/report.pdf"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.DOCUMENT
    assert decision.content_type_hint == "document"
    assert decision.route_family is None
    assert decision.is_template_junk_candidate is False


@pytest.mark.parametrize(
    "ext", [".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico"]
)
def test_image_classified_as_asset(ext: str) -> None:
    """22. Images classify as ASSET with content_type_hint='image'."""
    raw = f"https://bitmesra.ac.in/images/photo{ext}"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.ASSET
    assert decision.content_type_hint == "image"
    assert decision.route_family is None
    assert decision.is_template_junk_candidate is False


@pytest.mark.parametrize("ext", [".css", ".woff", ".woff2", ".ttf", ".otf", ".eot"])
def test_style_or_font_classified_as_asset(ext: str) -> None:
    """23. CSS and font files classify as ASSET with hint='style_or_font'."""
    raw = f"https://bitmesra.ac.in/static/theme{ext}"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.ASSET
    assert decision.content_type_hint == "style_or_font"
    assert decision.route_family is None
    assert decision.is_template_junk_candidate is False


@pytest.mark.parametrize("ext", [".js", ".mjs"])
def test_script_classified_as_asset(ext: str) -> None:
    """24. JS files classify as ASSET with content_type_hint='script'."""
    raw = f"https://bitmesra.ac.in/scripts/app{ext}"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.ASSET
    assert decision.content_type_hint == "script"
    assert decision.route_family is None
    assert decision.is_template_junk_candidate is False


def test_protected_path_classified_as_protected_service() -> None:
    """25. Protected path classifies as PROTECTED_SERVICE."""
    raw = "https://bitmesra.ac.in/webmail/inbox"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.PROTECTED_SERVICE
    assert decision.content_type_hint is None
    assert decision.route_family is None
    assert decision.known_route_family is False
    assert decision.is_template_junk_candidate is False


def test_recognized_external_service() -> None:
    """26. Recognized external service host classifies as EXTERNAL_SERVICE."""
    raw = "https://docs.google.com/document/d/12345/edit"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.EXTERNAL_SERVICE
    assert decision.content_type_hint is None
    assert decision.route_family is None
    assert decision.is_template_junk_candidate is False


def test_ordinary_external_reference() -> None:
    """27. Ordinary external host classifies as EXTERNAL_REFERENCE."""
    raw = "https://example.org/about-us"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.EXTERNAL_REFERENCE
    assert decision.content_type_hint is None
    assert decision.route_family is None
    assert decision.is_template_junk_candidate is False


def test_malformed_url_classified_as_malformed() -> None:
    """28. Malformed inputs classify as MALFORMED with normalized_url=None."""
    raw = "http://"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.MALFORMED
    assert decision.normalized_url is None
    assert decision.route_family is None
    assert decision.is_template_junk_candidate is False
    assert decision.content_type_hint is None


def test_ordinary_bit_page() -> None:
    """29. Ordinary BIT page classifies as PAGE."""
    raw = "https://bitmesra.ac.in/admission/overview"
    decision = classify_url(raw)

    assert decision.classification == UrlClassification.PAGE
    assert decision.route_family == "admission"
    assert decision.known_route_family is True
    assert decision.is_template_junk_candidate is False
    assert decision.content_type_hint == "page"


def test_never_less_restrictive_than_scope_policy() -> None:
    """30. CRAWL-014 never weakens CRAWL-007 scope security classifications."""
    test_urls = [
        "http://",
        "https://bitmesra.ac.in/login",
        "https://bitmesra.ac.in/signin/user",
        "https://erp.bitmesra.ac.in/portal",
        "https://docs.google.com/forms",
        "https://wikipedia.org/wiki/BIT_Mesra",
        "https://bitmesra.ac.in/paper.pdf",
        "https://bitmesra.ac.in/img.png",
        "https://sub.bitmesra.ac.in/page",
    ]
    for url in test_urls:
        scope_res = evaluate_scope(url)
        class_res = classify_url(url)
        assert class_res.classification == scope_res.classification


# ---------------------------------------------------------------------------
# Section D: Purity, Immutability, and Architectural Isolation Tests
# ---------------------------------------------------------------------------


def test_purity_repeated_calls_produce_identical_results() -> None:
    """31. Calling classify_url repeatedly produces identical immutable results."""
    url = "https://bitmesra.ac.in/show/profile?cid=10"
    res1 = classify_url(url)
    res2 = classify_url(url)
    assert res1 == res2


def test_classification_decision_is_frozen_dataclass() -> None:
    """32. ClassificationDecision is a frozen dataclass."""
    assert is_dataclass(ClassificationDecision)
    decision = classify_url("https://bitmesra.ac.in/show")
    with pytest.raises(FrozenInstanceError):
        decision.route_family = "tampered"  # type: ignore[misc]


def test_caller_provided_normalization_result() -> None:
    """Passing a valid pre-computed normalization_result avoids re-normalization."""
    raw = "https://bitmesra.ac.in/show"
    norm = normalize_url(raw)
    decision = classify_url(raw, normalization_result=norm)
    assert decision.normalized_url == "https://bitmesra.ac.in/show"
    assert decision.route_family == "show"


def test_normalization_result_mismatch_raises() -> None:
    """Passing a mismatched normalization_result raises ValueError."""
    norm = normalize_url("https://bitmesra.ac.in/other")
    with pytest.raises(ValueError, match="does not match caller raw_url"):
        classify_url("https://bitmesra.ac.in/show", normalization_result=norm)


def test_zero_db_imports_in_classification_package() -> None:
    """33. Ensure classification package does not import SQLite or DB modules."""
    for mod_name in sys.modules:
        if mod_name.startswith("bit_crawler.classification"):
            mod = sys.modules[mod_name]
            assert "sqlite3" not in getattr(mod, "__dict__", {})
            assert "bit_crawler.db" not in getattr(mod, "__dict__", {})


def test_zero_network_use_guaranteed(monkeypatch: pytest.MonkeyPatch) -> None:
    """34. Execution uses zero sockets or network calls."""

    def _fail_socket(*args: object, **kwargs: object) -> None:
        pytest.fail("Network socket creation is strictly forbidden in classify_url")

    monkeypatch.setattr(socket, "socket", _fail_socket)
    classify_url("https://bitmesra.ac.in/show/test")


def test_no_scheduler_imported_in_classification() -> None:
    """35. Classification package has no scheduler dependency."""
    import bit_crawler.classification
    import bit_crawler.classification.classifier

    assert not hasattr(bit_crawler.classification, "scheduler")
    assert not hasattr(bit_crawler.classification.classifier, "scheduler")

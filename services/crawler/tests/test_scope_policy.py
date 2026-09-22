"""Deterministic tests for URL scope policy evaluation (CRAWL-007).

Offline, deterministic tests verifying host boundaries, safety precedence,
token-boundary matching, document/asset classification, percent-encoded
inspection views, and malformed inputs. Zero network access and zero database.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from bit_crawler.normalization import normalize_url
from bit_crawler.registry.enums import UrlClassification
from bit_crawler.scope import (
    ALLOWED_HOST,
    DOCUMENT_EXTENSIONS,
    IMAGE_EXTENSIONS,
    PROTECTED_TOKENS,
    SCRIPT_EXTENSIONS,
    STYLE_FONT_EXTENSIONS,
    HostScope,
    ScopeAction,
    ScopeDecision,
    evaluate_scope,
)

# =============================================================================
# 1. Exact Allowed Host and Alias Tests
# =============================================================================


def test_allowed_host_public_page() -> None:
    decision = evaluate_scope("https://bitmesra.ac.in/about")
    assert decision.raw_url == "https://bitmesra.ac.in/about"
    assert decision.normalized_url == "https://bitmesra.ac.in/about"
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PAGE
    assert decision.action == ScopeAction.FETCH_CANDIDATE
    assert decision.reasons == ("allowed_internal_page",)


def test_www_alias_maps_to_allowed_host() -> None:
    decision = evaluate_scope("https://www.bitmesra.ac.in/admissions/overview")
    assert decision.normalized_url == "https://bitmesra.ac.in/admissions/overview"
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PAGE
    assert decision.action == ScopeAction.FETCH_CANDIDATE


def test_uppercase_scheme_and_host_normalized() -> None:
    decision = evaluate_scope("HTTPS://BITMESRA.AC.IN/departments/cse")
    assert decision.normalized_url == "https://bitmesra.ac.in/departments/cse"
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PAGE
    assert decision.action == ScopeAction.FETCH_CANDIDATE


# =============================================================================
# 2. Safety Precedence Tests (Mandatory Correction 1)
# =============================================================================


def test_safety_precedence_login_pdf() -> None:
    """Protected path taking precedence over document extension (.pdf)."""
    decision = evaluate_scope("https://bitmesra.ac.in/login/manual.pdf")
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PROTECTED_SERVICE
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("protected_service",)


def test_safety_precedence_erp_js() -> None:
    """Protected path taking precedence over script extension (.js)."""
    decision = evaluate_scope("https://bitmesra.ac.in/erp/app.js")
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PROTECTED_SERVICE
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("protected_service",)


def test_safety_precedence_webmail_css() -> None:
    """Protected path taking precedence over style extension (.css)."""
    decision = evaluate_scope("https://bitmesra.ac.in/webmail/help.css")
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PROTECTED_SERVICE
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("protected_service",)


def test_safety_precedence_query_protected_token_with_pdf() -> None:
    """Protected signal in query parameters takes precedence over file extension."""
    decision = evaluate_scope("https://bitmesra.ac.in/download.pdf?auth=required")
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PROTECTED_SERVICE
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("protected_service",)


# =============================================================================
# 3. Token-Boundary Matching Tests (Mandatory Correction 2)
# =============================================================================


@pytest.mark.parametrize(
    "url",
    [
        "https://bitmesra.ac.in/accounting",
        "https://bitmesra.ac.in/author",
        "https://bitmesra.ac.in/students/accounting",
        "https://bitmesra.ac.in/departments/oauthresearch",
        "https://bitmesra.ac.in/students",
        "https://bitmesra.ac.in/fees",
        "https://bitmesra.ac.in/admissions",
        "https://bitmesra.ac.in/placement",
    ],
)
def test_boundary_aware_non_protected_tokens(url: str) -> None:
    """Non-protected tokens like 'accounting', 'author', 'oauthresearch'
    must NOT falsely trigger protection.
    """
    decision = evaluate_scope(url)
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PAGE
    assert decision.action == ScopeAction.FETCH_CANDIDATE
    assert decision.reasons == ("allowed_internal_page",)


@pytest.mark.parametrize(
    "url",
    [
        "https://bitmesra.ac.in/account/login",
        "https://bitmesra.ac.in/auth/",
        "https://bitmesra.ac.in/reset-password",
        "https://bitmesra.ac.in/admin/login.aspx",
        "https://bitmesra.ac.in/user_password_reset",
        "https://bitmesra.ac.in/portal?login=true",
        "https://bitmesra.ac.in/portal?action=sign-in",
        "https://bitmesra.ac.in/signin",
    ],
)
def test_boundary_aware_protected_tokens_matched(url: str) -> None:
    """Discrete tokens or delimited segments must correctly trigger
    protected service.
    """
    decision = evaluate_scope(url)
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PROTECTED_SERVICE
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("protected_service",)


# =============================================================================
# 4. Disallowed Subdomain Tests
# =============================================================================


def test_disallowed_subdomain_unprotected() -> None:
    decision = evaluate_scope("https://research.bitmesra.ac.in/publications")
    assert decision.host_scope == HostScope.DISALLOWED_SUBDOMAIN
    assert decision.classification == UrlClassification.OTHER
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("disallowed_subdomain",)


def test_disallowed_subdomain_alumni() -> None:
    decision = evaluate_scope("https://alumni.bitmesra.ac.in/members")
    assert decision.host_scope == HostScope.DISALLOWED_SUBDOMAIN
    assert decision.classification == UrlClassification.OTHER
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("disallowed_subdomain",)


def test_disallowed_subdomain_protected() -> None:
    decision = evaluate_scope("https://erp.bitmesra.ac.in/portal")
    assert decision.host_scope == HostScope.DISALLOWED_SUBDOMAIN
    assert decision.classification == UrlClassification.PROTECTED_SERVICE
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("disallowed_subdomain", "protected_service")


def test_disallowed_subdomain_webmail() -> None:
    decision = evaluate_scope("https://webmail.bitmesra.ac.in/src/login.php")
    assert decision.host_scope == HostScope.DISALLOWED_SUBDOMAIN
    assert decision.classification == UrlClassification.PROTECTED_SERVICE
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("disallowed_subdomain", "protected_service")


# =============================================================================
# 5. External Host Tests
# =============================================================================


@pytest.mark.parametrize(
    "url",
    [
        "https://doi.org/10.1000/182",
        "https://dx.doi.org/10.1000/182",
        "https://ieeexplore.ieee.org/document/12345",
        "https://arxiv.org/abs/2101.00001",
        "https://wikipedia.org/wiki/Birla_Institute_of_Technology",
        "https://gov.in/portal",
    ],
)
def test_external_reference(url: str) -> None:
    decision = evaluate_scope(url)
    assert decision.host_scope == HostScope.EXTERNAL
    assert decision.classification == UrlClassification.EXTERNAL_REFERENCE
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("external_reference",)


@pytest.mark.parametrize(
    "url",
    [
        "https://forms.gle/xyz123",
        "https://docs.google.com/forms/d/e/123/viewform",
        "https://youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtu.be/dQw4w9WgXcQ",
        "https://linkedin.com/school/bit-mesra",
        "https://facebook.com/bitmesra",
        "https://twitter.com/bitmesra",
    ],
)
def test_external_service(url: str) -> None:
    decision = evaluate_scope(url)
    assert decision.host_scope == HostScope.EXTERNAL
    assert decision.classification == UrlClassification.EXTERNAL_SERVICE
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("external_service",)


# =============================================================================
# 6. Document Tests
# =============================================================================


@pytest.mark.parametrize(
    ("url", "ext"),
    [
        ("https://bitmesra.ac.in/uploads/syllabus.pdf", ".pdf"),
        ("https://bitmesra.ac.in/uploads/guidelines.PDF", ".PDF"),
        ("https://bitmesra.ac.in/docs/form.doc", ".doc"),
        ("https://bitmesra.ac.in/docs/application.docx", ".docx"),
        ("https://bitmesra.ac.in/finance/budget.xls", ".xls"),
        ("https://bitmesra.ac.in/finance/sheet.xlsx", ".xlsx"),
        ("https://bitmesra.ac.in/presentations/seminar.ppt", ".ppt"),
        ("https://bitmesra.ac.in/presentations/slides.pptx", ".pptx"),
        ("https://bitmesra.ac.in/uploads/syllabus.pdf?v=2", ".pdf"),
    ],
)
def test_document_extensions(url: str, ext: str) -> None:
    decision = evaluate_scope(url)
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.DOCUMENT
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("document_extension",)


# =============================================================================
# 7. Asset Tests
# =============================================================================


@pytest.mark.parametrize(
    "url",
    [
        "https://bitmesra.ac.in/images/logo.png",
        "https://bitmesra.ac.in/images/photo.jpg",
        "https://bitmesra.ac.in/images/photo.jpeg",
        "https://bitmesra.ac.in/images/anim.gif",
        "https://bitmesra.ac.in/images/graphic.webp",
        "https://bitmesra.ac.in/images/diagram.svg",
        "https://bitmesra.ac.in/favicon.ico",
    ],
)
def test_image_assets(url: str) -> None:
    decision = evaluate_scope(url)
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.ASSET
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("image_asset",)


@pytest.mark.parametrize(
    "url",
    [
        "https://bitmesra.ac.in/css/main.css",
        "https://bitmesra.ac.in/fonts/inter.woff",
        "https://bitmesra.ac.in/fonts/inter.woff2",
        "https://bitmesra.ac.in/fonts/font.ttf",
        "https://bitmesra.ac.in/fonts/font.otf",
        "https://bitmesra.ac.in/fonts/font.eot",
    ],
)
def test_style_font_assets(url: str) -> None:
    decision = evaluate_scope(url)
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.ASSET
    assert decision.action == ScopeAction.IGNORE_CONTENT
    assert decision.reasons == ("style_or_font_asset",)


@pytest.mark.parametrize(
    "url",
    [
        "https://bitmesra.ac.in/js/bundle.js",
        "https://bitmesra.ac.in/js/main.mjs",
    ],
)
def test_script_assets(url: str) -> None:
    decision = evaluate_scope(url)
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.ASSET
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("script_asset",)


# =============================================================================
# 8. Malformed and Review-Required Tests
# =============================================================================


@pytest.mark.parametrize(
    "url",
    [
        "ftp://bitmesra.ac.in/files",
        "https://bitmesra.ac.in/https://other.com",
        "https://user:pass@bitmesra.ac.in/secret",
        "not_a_valid_url",
        "://broken",
    ],
)
def test_malformed_urls(url: str) -> None:
    decision = evaluate_scope(url)
    assert decision.host_scope == HostScope.MALFORMED
    assert decision.classification == UrlClassification.MALFORMED
    assert decision.action == ScopeAction.REVIEW
    assert decision.normalized_url is None
    assert len(decision.reasons) > 0


# =============================================================================
# 9. Normalization Consistency Tests (Mandatory Correction 3)
# =============================================================================


def test_normalization_result_passed_matching() -> None:
    norm = normalize_url("https://bitmesra.ac.in/about")
    decision = evaluate_scope("https://bitmesra.ac.in/about", normalization_result=norm)
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PAGE
    assert decision.action == ScopeAction.FETCH_CANDIDATE


def test_normalization_result_mismatch_raises_value_error() -> None:
    norm = normalize_url("https://bitmesra.ac.in/other")
    with pytest.raises(ValueError, match="does not match caller raw_url"):
        evaluate_scope("https://bitmesra.ac.in/about", normalization_result=norm)


# =============================================================================
# 10. Immutability and Determinism Tests
# =============================================================================


def test_scope_decision_immutability() -> None:
    decision = evaluate_scope("https://bitmesra.ac.in/syllabus.pdf")
    assert isinstance(decision, ScopeDecision)
    with pytest.raises(FrozenInstanceError):
        decision.action = ScopeAction.FETCH_CANDIDATE  # type: ignore[misc]


def test_determinism_identical_runs() -> None:
    d1 = evaluate_scope("https://bitmesra.ac.in/admissions")
    d2 = evaluate_scope("https://bitmesra.ac.in/admissions")
    assert d1 == d2
    assert hash(d1) == hash(d2)


def test_constants_coverage() -> None:
    assert ALLOWED_HOST == "bitmesra.ac.in"
    assert ".pdf" in DOCUMENT_EXTENSIONS
    assert ".png" in IMAGE_EXTENSIONS
    assert ".css" in STYLE_FONT_EXTENSIONS
    assert ".js" in SCRIPT_EXTENSIONS
    assert "login" in PROTECTED_TOKENS


# =============================================================================
# 11. Percent-Encoded Inspection View Tests (Safety Blocker Fix)
# =============================================================================


@pytest.mark.parametrize(
    "raw_url",
    [
        "https://bitmesra.ac.in/%6Cogin",
        "https://bitmesra.ac.in/%61uth/",
        "https://bitmesra.ac.in/portal?next=%2Flogin",
        "https://bitmesra.ac.in/portal?redirect=%2Faccount%2Fsignin",
        "https://bitmesra.ac.in/%72eset-%70assword",
        "https://bitmesra.ac.in/admin/%6Cogin.aspx",
        "https://bitmesra.ac.in/portal?action=%73ign-in",
    ],
)
def test_percent_encoded_protected_service_detection(raw_url: str) -> None:
    """Percent-encoded tokens in path or query must be safely decoded for
    inspection, triggering PROTECTED_SERVICE + REGISTER_ONLY without mutating
    canonical URL identity.
    """
    decision = evaluate_scope(raw_url)
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PROTECTED_SERVICE
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("protected_service",)
    # Canonical URL identity must be preserved exactly
    assert decision.raw_url == raw_url
    assert decision.normalized_url == raw_url


@pytest.mark.parametrize(
    "raw_url",
    [
        "https://bitmesra.ac.in/%61ccounting",
        "https://bitmesra.ac.in/%61uthor",
        "https://bitmesra.ac.in/departments/%6Fauthresearch",
        "https://bitmesra.ac.in/portal?subject=Research%20and%20Development",
        "https://bitmesra.ac.in/search?q=%66ees",
        "https://bitmesra.ac.in/news/%73tudents",
    ],
)
def test_percent_encoded_non_protected_tokens_remain_page(raw_url: str) -> None:
    """Percent-decoding for inspection must not create broad false positives.
    Non-protected words remain PAGE + FETCH_CANDIDATE.
    """
    decision = evaluate_scope(raw_url)
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PAGE
    assert decision.action == ScopeAction.FETCH_CANDIDATE
    assert decision.reasons == ("allowed_internal_page",)
    assert decision.raw_url == raw_url
    assert decision.normalized_url == raw_url


def test_percent_encoded_protected_precedence_over_extension() -> None:
    """Percent-encoded protected path must supersede extension."""
    decision = evaluate_scope("https://bitmesra.ac.in/%6Cogin/manual.pdf")
    assert decision.host_scope == HostScope.ALLOWED
    assert decision.classification == UrlClassification.PROTECTED_SERVICE
    assert decision.action == ScopeAction.REGISTER_ONLY
    assert decision.reasons == ("protected_service",)
    assert decision.raw_url == "https://bitmesra.ac.in/%6Cogin/manual.pdf"
    assert decision.normalized_url == "https://bitmesra.ac.in/%6Cogin/manual.pdf"

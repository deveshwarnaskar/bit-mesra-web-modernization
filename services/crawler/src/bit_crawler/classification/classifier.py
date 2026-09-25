"""Deterministic offline URL classification registry (CRAWL-014).

Enriches initial scope decisions from CRAWL-007 with:
- Template junk candidate identification (MASTER_SPEC 11.9)
- Exact-casing route family detection (MASTER_SPEC 11.10)
- Content type hinting from URL evidence

Pure, offline, zero network access, zero database operations.
"""

from __future__ import annotations

from urllib.parse import unquote, urlsplit

from bit_crawler.classification.constants import (
    KNOWN_ROUTE_FAMILIES,
    TEMPLATE_JUNK_FILENAMES,
)
from bit_crawler.classification.models import ClassificationDecision
from bit_crawler.normalization.url import UrlNormalizationResult
from bit_crawler.registry.enums import UrlClassification
from bit_crawler.scope.policy import evaluate_scope


def classify_url(
    raw_url: str,
    *,
    normalization_result: UrlNormalizationResult | None = None,
) -> ClassificationDecision:
    """Classify a URL deterministically against scope, junk, and route families.

    Reuses CRAWL-007 evaluate_scope() as the initial safety/scope classification.
    Safe internal page candidates are further inspected for:
    - Route family (first non-empty decoded path segment, preserving exact casing)
    - Template junk candidate matching (exact final path segment against evidence)

    Safety precedence is strictly preserved: template junk matching never overrides
    MALFORMED, PROTECTED_SERVICE, EXTERNAL_SERVICE, EXTERNAL_REFERENCE, DOCUMENT,
    or ASSET.
    """
    scope_decision = evaluate_scope(raw_url, normalization_result=normalization_result)

    # 1. Malformed / normalization review required
    if scope_decision.classification == UrlClassification.MALFORMED:
        return ClassificationDecision(
            raw_url=raw_url,
            normalized_url=None,
            classification=UrlClassification.MALFORMED,
            route_family=None,
            known_route_family=False,
            is_template_junk_candidate=False,
            content_type_hint=None,
            reasons=scope_decision.reasons,
        )

    # 2. Protected Service (security precedence over everything else)
    if scope_decision.classification == UrlClassification.PROTECTED_SERVICE:
        return ClassificationDecision(
            raw_url=raw_url,
            normalized_url=scope_decision.normalized_url,
            classification=UrlClassification.PROTECTED_SERVICE,
            route_family=None,
            known_route_family=False,
            is_template_junk_candidate=False,
            content_type_hint=None,
            reasons=scope_decision.reasons,
        )

    # 3. External Service
    if scope_decision.classification == UrlClassification.EXTERNAL_SERVICE:
        return ClassificationDecision(
            raw_url=raw_url,
            normalized_url=scope_decision.normalized_url,
            classification=UrlClassification.EXTERNAL_SERVICE,
            route_family=None,
            known_route_family=False,
            is_template_junk_candidate=False,
            content_type_hint=None,
            reasons=scope_decision.reasons,
        )

    # 4. External Reference
    if scope_decision.classification == UrlClassification.EXTERNAL_REFERENCE:
        return ClassificationDecision(
            raw_url=raw_url,
            normalized_url=scope_decision.normalized_url,
            classification=UrlClassification.EXTERNAL_REFERENCE,
            route_family=None,
            known_route_family=False,
            is_template_junk_candidate=False,
            content_type_hint=None,
            reasons=scope_decision.reasons,
        )

    # 5. Other (e.g. disallowed subdomain)
    if scope_decision.classification == UrlClassification.OTHER:
        return ClassificationDecision(
            raw_url=raw_url,
            normalized_url=scope_decision.normalized_url,
            classification=UrlClassification.OTHER,
            route_family=None,
            known_route_family=False,
            is_template_junk_candidate=False,
            content_type_hint=None,
            reasons=scope_decision.reasons,
        )

    # 6. Document
    if scope_decision.classification == UrlClassification.DOCUMENT:
        return ClassificationDecision(
            raw_url=raw_url,
            normalized_url=scope_decision.normalized_url,
            classification=UrlClassification.DOCUMENT,
            route_family=None,
            known_route_family=False,
            is_template_junk_candidate=False,
            content_type_hint="document",
            reasons=scope_decision.reasons,
        )

    # 7. Asset
    if scope_decision.classification == UrlClassification.ASSET:
        hint = "asset"
        if "image_asset" in scope_decision.reasons:
            hint = "image"
        elif "style_or_font_asset" in scope_decision.reasons:
            hint = "style_or_font"
        elif "script_asset" in scope_decision.reasons:
            hint = "script"

        return ClassificationDecision(
            raw_url=raw_url,
            normalized_url=scope_decision.normalized_url,
            classification=UrlClassification.ASSET,
            route_family=None,
            known_route_family=False,
            is_template_junk_candidate=False,
            content_type_hint=hint,
            reasons=scope_decision.reasons,
        )

    # 8. Safe Internal Page Candidate (PAGE)
    # Parse path from normalized URL
    norm_url = scope_decision.normalized_url or ""
    path = urlsplit(norm_url).path

    # Route family: first non-empty decoded path segment, preserving source case
    segments = [unquote(s) for s in path.split("/") if s]
    if segments:
        route_family = segments[0]
        known_route_family = route_family in KNOWN_ROUTE_FAMILIES
    else:
        route_family = None
        known_route_family = False

    # Template junk candidate: exact final path segment check against registry
    clean_path = path.rstrip("/")
    if clean_path:
        final_segment = unquote(clean_path.rsplit("/", 1)[-1])
        is_template_junk = final_segment in TEMPLATE_JUNK_FILENAMES
    else:
        is_template_junk = False

    if is_template_junk:
        classification = UrlClassification.LEGACY_TEMPLATE_JUNK_CANDIDATE
        reasons = (*scope_decision.reasons, "legacy_template_junk_candidate")
    else:
        classification = UrlClassification.PAGE
        reasons = scope_decision.reasons

    return ClassificationDecision(
        raw_url=raw_url,
        normalized_url=scope_decision.normalized_url,
        classification=classification,
        route_family=route_family,
        known_route_family=known_route_family,
        is_template_junk_candidate=is_template_junk,
        content_type_hint="page",
        reasons=reasons,
    )


__all__ = ["classify_url"]

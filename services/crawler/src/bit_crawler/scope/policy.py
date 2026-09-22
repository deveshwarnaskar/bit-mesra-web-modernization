"""Deterministic, offline scope policy evaluation (CRAWL-007).

Evaluates normalized URLs against host boundary, document extensions,
asset categories, and protected service signals before any HTTP request exists.

Zero network access, zero database operations, and strictly pure.
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit

from bit_crawler.normalization.url import UrlNormalizationResult, normalize_url
from bit_crawler.registry.enums import UrlClassification
from bit_crawler.scope.models import HostScope, ScopeAction, ScopeDecision

ALLOWED_HOST = "bitmesra.ac.in"

DOCUMENT_EXTENSIONS: frozenset[str] = frozenset(
    {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx"}
)

IMAGE_EXTENSIONS: frozenset[str] = frozenset(
    {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico"}
)

STYLE_FONT_EXTENSIONS: frozenset[str] = frozenset(
    {".css", ".woff", ".woff2", ".ttf", ".otf", ".eot"}
)

SCRIPT_EXTENSIONS: frozenset[str] = frozenset({".js", ".mjs"})

PROTECTED_TOKENS: frozenset[str] = frozenset(
    {
        "login",
        "signin",
        "sign-in",
        "auth",
        "oauth",
        "authentication",
        "account",
        "password",
        "webmail",
        "erp",
    }
)

RECOGNIZED_EXTERNAL_REFERENCES: frozenset[str] = frozenset(
    {
        "doi.org",
        "dx.doi.org",
        "ieeexplore.ieee.org",
        "sciencedirect.com",
        "springer.com",
        "researchgate.net",
        "ncbi.nlm.nih.gov",
        "arxiv.org",
        "wiley.com",
        "nature.com",
    }
)

RECOGNIZED_EXTERNAL_SERVICES: frozenset[str] = frozenset(
    {
        "forms.gle",
        "docs.google.com",
        "youtube.com",
        "youtu.be",
        "facebook.com",
        "twitter.com",
        "x.com",
        "linkedin.com",
        "instagram.com",
    }
)


def _get_path_extension(path: str) -> str:
    """Return the lowercase file extension of the last path segment, or empty string."""
    last_segment = path.rstrip("/").rsplit("/", 1)[-1]
    if "." in last_segment:
        return "." + last_segment.rsplit(".", 1)[-1].lower()
    return ""


def _has_protected_tokens(host: str, path: str, query: str) -> bool:
    """Check whether host, path, or query contains any protected service tokens.

    Boundary-aware and token-aware to avoid false positives like 'accounting',
    'author', 'students', 'fees', or 'oauthresearch'.
    """
    # 1. Host tokens (e.g. erp.bitmesra.ac.in -> erp)
    host_labels = set(host.lower().split("."))
    if host_labels & PROTECTED_TOKENS:
        return True

    # 2. Path tokens
    segments = [s.strip() for s in path.split("/") if s.strip()]
    for segment in segments:
        seg_lower = segment.lower()
        if seg_lower in PROTECTED_TOKENS:
            return True
        stem = seg_lower.rsplit(".", 1)[0] if "." in seg_lower else seg_lower
        if stem in PROTECTED_TOKENS:
            return True
        sub_tokens = set(re.split(r"[_\-+\s]+", stem))
        if sub_tokens & PROTECTED_TOKENS:
            return True

    # 3. Query tokens
    if query:
        pairs = [p for p in query.split("&") if p]
        for pair in pairs:
            parts = pair.split("=", 1)
            key = parts[0].strip().lower()
            val = parts[1].strip().lower() if len(parts) > 1 else ""
            if key in PROTECTED_TOKENS or val in PROTECTED_TOKENS:
                return True
            key_tokens = set(re.split(r"[_\-+\s.]+", key))
            val_tokens = set(re.split(r"[_\-+\s.]+", val))
            if (key_tokens & PROTECTED_TOKENS) or (val_tokens & PROTECTED_TOKENS):
                return True
            # Also check if val has path components (e.g. redirect=/auth/login)
            val_segments = [s.strip() for s in val.split("/") if s.strip()]
            for vseg in val_segments:
                if vseg in PROTECTED_TOKENS:
                    return True
                vstem = vseg.rsplit(".", 1)[0] if "." in vseg else vseg
                if vstem in PROTECTED_TOKENS:
                    return True
                vsub = set(re.split(r"[_\-+\s]+", vstem))
                if vsub & PROTECTED_TOKENS:
                    return True

    return False


def _is_external_reference(host: str) -> bool:
    lower_host = host.lower()
    for ref in RECOGNIZED_EXTERNAL_REFERENCES:
        if lower_host == ref or lower_host.endswith("." + ref):
            return True
    return False


def _is_external_service(host: str) -> bool:
    lower_host = host.lower()
    for srv in RECOGNIZED_EXTERNAL_SERVICES:
        if lower_host == srv or lower_host.endswith("." + srv):
            return True
    return False


def evaluate_scope(
    raw_url: str,
    *,
    normalization_result: UrlNormalizationResult | None = None,
) -> ScopeDecision:
    """Evaluate crawl scope and classification for a raw URL deterministically.

    Classification Precedence:
        1. Malformed / review-required inputs -> MALFORMED + REVIEW
        2. Host scope (ALLOWED, DISALLOWED_SUBDOMAIN, EXTERNAL)
        3. For allowed host:
           a. Protected service detection -> PROTECTED_SERVICE + REGISTER_ONLY
           b. Document detection -> DOCUMENT + REGISTER_ONLY
           c. Asset detection -> ASSET + REGISTER_ONLY / IGNORE_CONTENT
           d. Public page fallback -> PAGE + FETCH_CANDIDATE

    Protected-service evidence strictly takes precedence over file extensions
    (e.g., /login/manual.pdf and /erp/app.js are PROTECTED_SERVICE).
    """
    if normalization_result is not None:
        if normalization_result.raw_url != raw_url:
            raise ValueError(
                f"normalization_result.raw_url ({normalization_result.raw_url!r}) "
                f"does not match caller raw_url ({raw_url!r})"
            )
        norm = normalization_result
    else:
        norm = normalize_url(raw_url)

    # 1. Malformed / normalization review required
    if norm.review_required or norm.normalized_url is None:
        return ScopeDecision(
            raw_url=raw_url,
            normalized_url=None,
            host_scope=HostScope.MALFORMED,
            classification=UrlClassification.MALFORMED,
            action=ScopeAction.REVIEW,
            reasons=norm.warnings or ("malformed_url",),
        )

    parts = urlsplit(norm.normalized_url)
    host = parts.hostname or ""
    path = parts.path
    query = parts.query

    # 2. Host Scope Resolution
    # Exact allowed host
    if host == ALLOWED_HOST:
        host_scope = HostScope.ALLOWED
    elif host.endswith("." + ALLOWED_HOST):
        host_scope = HostScope.DISALLOWED_SUBDOMAIN
    else:
        host_scope = HostScope.EXTERNAL

    # 3. Disallowed Subdomain Handling
    if host_scope == HostScope.DISALLOWED_SUBDOMAIN:
        if _has_protected_tokens(host, path, query):
            return ScopeDecision(
                raw_url=raw_url,
                normalized_url=norm.normalized_url,
                host_scope=host_scope,
                classification=UrlClassification.PROTECTED_SERVICE,
                action=ScopeAction.REGISTER_ONLY,
                reasons=("disallowed_subdomain", "protected_service"),
            )
        return ScopeDecision(
            raw_url=raw_url,
            normalized_url=norm.normalized_url,
            host_scope=host_scope,
            classification=UrlClassification.OTHER,
            action=ScopeAction.REGISTER_ONLY,
            reasons=("disallowed_subdomain",),
        )

    # 4. External Host Handling
    if host_scope == HostScope.EXTERNAL:
        if _is_external_service(host):
            return ScopeDecision(
                raw_url=raw_url,
                normalized_url=norm.normalized_url,
                host_scope=host_scope,
                classification=UrlClassification.EXTERNAL_SERVICE,
                action=ScopeAction.REGISTER_ONLY,
                reasons=("external_service",),
            )
        # Default external reference
        return ScopeDecision(
            raw_url=raw_url,
            normalized_url=norm.normalized_url,
            host_scope=host_scope,
            classification=UrlClassification.EXTERNAL_REFERENCE,
            action=ScopeAction.REGISTER_ONLY,
            reasons=("external_reference",),
        )

    # 5. Allowed Host Precedence:
    # Priority A: Protected Service Detection
    # (takes precedence over document and asset extensions)
    if _has_protected_tokens(host, path, query):
        return ScopeDecision(
            raw_url=raw_url,
            normalized_url=norm.normalized_url,
            host_scope=host_scope,
            classification=UrlClassification.PROTECTED_SERVICE,
            action=ScopeAction.REGISTER_ONLY,
            reasons=("protected_service",),
        )

    ext = _get_path_extension(path)

    # Priority B: Document Detection
    if ext in DOCUMENT_EXTENSIONS:
        return ScopeDecision(
            raw_url=raw_url,
            normalized_url=norm.normalized_url,
            host_scope=host_scope,
            classification=UrlClassification.DOCUMENT,
            action=ScopeAction.REGISTER_ONLY,
            reasons=("document_extension",),
        )

    # Priority C: Asset Detection
    if ext in IMAGE_EXTENSIONS:
        return ScopeDecision(
            raw_url=raw_url,
            normalized_url=norm.normalized_url,
            host_scope=host_scope,
            classification=UrlClassification.ASSET,
            action=ScopeAction.REGISTER_ONLY,
            reasons=("image_asset",),
        )

    if ext in STYLE_FONT_EXTENSIONS:
        return ScopeDecision(
            raw_url=raw_url,
            normalized_url=norm.normalized_url,
            host_scope=host_scope,
            classification=UrlClassification.ASSET,
            action=ScopeAction.IGNORE_CONTENT,
            reasons=("style_or_font_asset",),
        )

    if ext in SCRIPT_EXTENSIONS:
        return ScopeDecision(
            raw_url=raw_url,
            normalized_url=norm.normalized_url,
            host_scope=host_scope,
            classification=UrlClassification.ASSET,
            action=ScopeAction.REGISTER_ONLY,
            reasons=("script_asset",),
        )

    # Priority D: Safe Public Page Candidate Fallback
    return ScopeDecision(
        raw_url=raw_url,
        normalized_url=norm.normalized_url,
        host_scope=host_scope,
        classification=UrlClassification.PAGE,
        action=ScopeAction.FETCH_CANDIDATE,
        reasons=("allowed_internal_page",),
    )


__all__ = [
    "ALLOWED_HOST",
    "DOCUMENT_EXTENSIONS",
    "IMAGE_EXTENSIONS",
    "STYLE_FONT_EXTENSIONS",
    "SCRIPT_EXTENSIONS",
    "PROTECTED_TOKENS",
    "evaluate_scope",
]

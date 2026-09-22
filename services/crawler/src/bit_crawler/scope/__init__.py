"""Deterministic, offline scope policy evaluation (CRAWL-007).

Evaluates normalized URLs against host boundary, document extensions,
asset categories, and protected service signals before any HTTP request exists.

Zero network access, zero database operations, and strictly pure.
"""

from __future__ import annotations

from bit_crawler.scope.models import HostScope, ScopeAction, ScopeDecision
from bit_crawler.scope.policy import (
    ALLOWED_HOST,
    DOCUMENT_EXTENSIONS,
    IMAGE_EXTENSIONS,
    PROTECTED_TOKENS,
    SCRIPT_EXTENSIONS,
    STYLE_FONT_EXTENSIONS,
    evaluate_scope,
)

__all__ = [
    "ALLOWED_HOST",
    "DOCUMENT_EXTENSIONS",
    "HostScope",
    "IMAGE_EXTENSIONS",
    "PROTECTED_TOKENS",
    "SCRIPT_EXTENSIONS",
    "STYLE_FONT_EXTENSIONS",
    "ScopeAction",
    "ScopeDecision",
    "evaluate_scope",
]

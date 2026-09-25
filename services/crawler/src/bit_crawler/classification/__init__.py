"""Deterministic offline URL classification registry (CRAWL-014).

Enriches coarse discovery scope decisions with template junk detection
and exact-casing route family metadata.
"""

from __future__ import annotations

from bit_crawler.classification.classifier import classify_url
from bit_crawler.classification.constants import (
    KNOWN_ROUTE_FAMILIES,
    TEMPLATE_JUNK_FILENAMES,
)
from bit_crawler.classification.models import ClassificationDecision

__all__ = [
    "ClassificationDecision",
    "KNOWN_ROUTE_FAMILIES",
    "TEMPLATE_JUNK_FILENAMES",
    "classify_url",
]

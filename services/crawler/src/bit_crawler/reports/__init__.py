"""Deterministic offline discovery reports (CRAWL-015).

Generates human-reviewable CSV and JSON discovery reports from the SQLite
URL registry using CRAWL-014 deterministic classification logic.
"""

from __future__ import annotations

from bit_crawler.reports.errors import (
    ReportDataError,
    ReportError,
    ReportValidationError,
)
from bit_crawler.reports.generator import DiscoveryReportGenerator
from bit_crawler.reports.models import DiscoveryReportBundle, ReportWriteResult

__all__ = [
    "DiscoveryReportBundle",
    "DiscoveryReportGenerator",
    "ReportDataError",
    "ReportError",
    "ReportValidationError",
    "ReportWriteResult",
]

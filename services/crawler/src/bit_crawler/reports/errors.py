"""Typed exceptions for deterministic discovery reports (CRAWL-015)."""

from __future__ import annotations


class ReportError(Exception):
    """Base exception for discovery reporting errors."""


class ReportValidationError(ReportError):
    """Raised when report configuration, arguments, or paths are invalid."""


class ReportDataError(ReportError):
    """Raised when database tables, rows, or classification data are invalid."""


__all__ = [
    "ReportDataError",
    "ReportError",
    "ReportValidationError",
]

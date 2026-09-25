"""Typed exceptions for crawler scheduler (CRAWL-013)."""

from __future__ import annotations


class SchedulerError(Exception):
    """Base error for crawler scheduler operations."""


class SchedulerValidationError(SchedulerError):
    """Raised when scheduler input or parameters fail validation."""


class InvalidStateTransitionError(SchedulerError):
    """Raised when an illegal crawl state transition is attempted."""


class SchedulerNotFoundError(SchedulerError):
    """Raised when a requested URL record is not found."""


__all__ = [
    "InvalidStateTransitionError",
    "SchedulerError",
    "SchedulerNotFoundError",
    "SchedulerValidationError",
]

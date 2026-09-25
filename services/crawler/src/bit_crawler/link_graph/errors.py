"""Typed errors for deterministic link-graph persistence (CRAWL-012)."""

from __future__ import annotations


class LinkGraphError(Exception):
    """Base error for link-graph persistence."""


class LinkGraphValidationError(LinkGraphError):
    """Caller input or stored link evidence failed validation."""


class LinkGraphNotFoundError(LinkGraphError):
    """A required persisted link or URL identity does not exist."""


__all__ = [
    "LinkGraphError",
    "LinkGraphNotFoundError",
    "LinkGraphValidationError",
]

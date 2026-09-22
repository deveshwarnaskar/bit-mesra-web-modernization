"""BIT Mesra public web modernization - crawler package.

Ticket CRAWL-001: project skeleton only. No network, no crawling logic.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__", "health"]


def health() -> dict[str, str]:
    """Return a deterministic package health marker for trivial smoke checks."""
    return {"status": "ok", "package": "bit_crawler", "version": __version__}

"""Health smoke tests for the crawler package skeleton (CRAWL-001)."""

from __future__ import annotations

from bit_crawler import __version__, health


def test_package_version_is_declared_string() -> None:
    assert isinstance(__version__, str)
    assert __version__


def test_health_marker_is_deterministic() -> None:
    assert health() == {
        "status": "ok",
        "package": "bit_crawler",
        "version": "0.1.0",
    }


def test_health_marker_is_stable_across_calls() -> None:
    assert health() == health()

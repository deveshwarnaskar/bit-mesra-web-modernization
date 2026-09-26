"""Deterministic safety configuration banner formatting (CRAWL-016).

Prints the full safety configuration boundary block before any outbound
HTTP requests are attempted.
"""

from __future__ import annotations


def format_safety_banner(*, live_enabled: bool, max_urls: int) -> str:
    """Format the mandatory deterministic safety banner."""
    live_status = "enabled" if live_enabled else "disabled"
    return (
        "============================================================\n"
        "BIT MESRA CRAWLER — CONTROLLED SMOKE CRAWL SAFETY CONFIG\n"
        "============================================================\n"
        f"LIVE NETWORK: {live_status}\n"
        "ALLOWED HOST: bitmesra.ac.in\n"
        "HOST ALIAS: www.bitmesra.ac.in -> bitmesra.ac.in\n"
        "FOLLOW SUBDOMAINS: false\n"
        "FOLLOW REDIRECTS: false\n"
        "METHODS: GET, HEAD\n"
        "SMOKE METHOD: GET\n"
        "CONCURRENCY: 1\n"
        "REQUESTS/SECOND: 0.5\n"
        "TIMEOUT: 20 seconds\n"
        "MAX RETRIES: 2\n"
        "AUTHENTICATION: false\n"
        "COOKIES: disabled\n"
        "FORM SUBMISSION: false\n"
        "JAVASCRIPT: false\n"
        f"MAX CONTENT URLS THIS INVOCATION: {max_urls}\n"
        "ROBOTS POLICY: required\n"
        "============================================================\n"
    )


__all__ = ["format_safety_banner"]

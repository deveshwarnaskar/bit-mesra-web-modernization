"""Deterministic tests for conservative URL normalization (CRAWL-004).

The tests use only the standard library and never touch the network. They
verify the identity rules from the master spec: safe transformations happen
only for scheme/host/fragment/default-port/percent-triplet hex casing, and any
malformed, ambiguous, or suspicious input becomes ``review_required`` with a
machine-readable warning instead of being silently repaired.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from bit_crawler.db import connect_database, migrate
from bit_crawler.normalization import UrlNormalizationResult, normalize_url
from bit_crawler.registry import RegistryRepository


@pytest.fixture
def repo(tmp_path: Path) -> tuple[RegistryRepository, sqlite3.Connection]:
    """A repository bound to a freshly migrated temporary database."""
    database = tmp_path / "registry.db"
    migrate(database)
    connection = connect_database(database)
    repo_instance = RegistryRepository(connection)
    try:
        yield repo_instance, connection
    finally:
        connection.close()


def result(raw_url: str) -> UrlNormalizationResult:
    """Shorthand returning the full normalization result for a raw URL."""
    return normalize_url(raw_url)


def test_lowercase_scheme() -> None:
    normalized = result("HTTPS://example.com/A").normalized_url
    assert normalized == "https://example.com/A"


def test_lowercase_hostname() -> None:
    normalized = result("https://BITMESRA.AC.IN/A").normalized_url
    assert normalized == "https://bitmesra.ac.in/A"


def test_www_alias_maps_to_bitmesra() -> None:
    normalized = result("https://www.bitmesra.ac.in/Show_profile/123").normalized_url
    assert normalized == "https://bitmesra.ac.in/Show_profile/123"


def test_fragment_removed() -> None:
    normalized = result("https://bitmesra.ac.in/a#section").normalized_url
    assert normalized == "https://bitmesra.ac.in/a"


def test_path_case_preserved() -> None:
    normalized = result("https://bitmesra.ac.in/Show_profile/123").normalized_url
    assert normalized == "https://bitmesra.ac.in/Show_profile/123"
    lower = result("https://bitmesra.ac.in/show_profile/123").normalized_url
    assert lower == "https://bitmesra.ac.in/show_profile/123"
    assert lower != normalized


def test_query_order_preserved() -> None:
    normalized = result("https://bitmesra.ac.in/updates?a=1&b=2").normalized_url
    assert normalized == "https://bitmesra.ac.in/updates?a=1&b=2"
    reversed_order = result("https://bitmesra.ac.in/updates?b=2&a=1").normalized_url
    assert reversed_order == "https://bitmesra.ac.in/updates?b=2&a=1"
    assert reversed_order != normalized


def test_duplicate_query_keys_preserved() -> None:
    normalized = result("https://bitmesra.ac.in/find?id=1&id=2&id=3").normalized_url
    assert normalized == "https://bitmesra.ac.in/find?id=1&id=2&id=3"


def test_cid_pid_deptid_query_preserved() -> None:
    raw = "https://bitmesra.ac.in/content?id=12699&cid=1&pid=2&deptid=3"
    normalized = result(raw).normalized_url
    assert normalized == "https://bitmesra.ac.in/content?id=12699&cid=1&pid=2&deptid=3"


def test_trailing_slash_preserved() -> None:
    with_slash = result("https://bitmesra.ac.in/updates/").normalized_url
    without_slash = result("https://bitmesra.ac.in/updates").normalized_url
    assert with_slash == "https://bitmesra.ac.in/updates/"
    assert without_slash == "https://bitmesra.ac.in/updates"
    assert with_slash != without_slash


def test_repeated_slashes_preserved() -> None:
    normalized = result("https://bitmesra.ac.in/a//b///c").normalized_url
    assert normalized == "https://bitmesra.ac.in/a//b///c"


def test_dot_segments_not_collapsed() -> None:
    normalized = result("https://bitmesra.ac.in/a/../b/./c").normalized_url
    assert normalized == "https://bitmesra.ac.in/a/../b/./c"


def test_default_http_port_removed() -> None:
    normalized = result("http://example.org:80/a").normalized_url
    assert normalized == "http://example.org/a"


def test_default_https_port_removed() -> None:
    normalized = result("https://example.org:443/a").normalized_url
    assert normalized == "https://example.org/a"


def test_non_default_port_preserved() -> None:
    normalized = result("https://example.org:8443/a").normalized_url
    assert normalized == "https://example.org:8443/a"
    http_custom = result("http://example.org:8080/a").normalized_url
    assert http_custom == "http://example.org:8080/a"


def test_valid_percent_triplet_hex_uppercased() -> None:
    normalized = result("https://example.org/a%7eb%2f").normalized_url
    assert normalized == "https://example.org/a%7Eb%2F"


def test_percent_encoding_not_decoded() -> None:
    normalized = result("https://example.org/a%7e").normalized_url
    assert normalized == "https://example.org/a%7E"
    assert "%7E" in normalized
    assert normalized.count("%7E") == 1


def test_encoded_slash_remains_encoded() -> None:
    normalized = result("https://bitmesra.ac.in/Show_profile%2F123").normalized_url
    assert normalized == "https://bitmesra.ac.in/Show_profile%2F123"
    assert "/Show_profile/123" not in normalized.replace("https://bitmesra.ac.in", "")


def test_invalid_percent_escape_review() -> None:
    outcome = result("https://example.org/a%zz")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "invalid_percent_escape" in outcome.warnings


def test_empty_url_review() -> None:
    outcome = result("")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert outcome.warnings == ("empty_url",)


def test_whitespace_only_review() -> None:
    outcome = result("   ")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert outcome.warnings == ("whitespace_only_url",)


def test_outer_whitespace_review_with_suggested_repair() -> None:
    outcome = result(" https://bitmesra.ac.in/foo ")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert outcome.warnings == ("outer_whitespace",)
    assert outcome.suggested_repair == "https://bitmesra.ac.in/foo"


def test_missing_scheme_review() -> None:
    outcome = result("//bitmesra.ac.in/foo")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "missing_scheme" in outcome.warnings


def test_relative_url_review() -> None:
    relative = result("/Show_profile/123")
    assert relative.review_required is True
    assert relative.normalized_url is None
    assert "relative_url" in relative.warnings
    hostless = result("bitmesra.ac.in/foo")
    assert hostless.review_required is True
    assert hostless.normalized_url is None


def test_missing_hostname_review() -> None:
    outcome = result("https:///just-path")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "missing_hostname" in outcome.warnings


def test_userinfo_review() -> None:
    outcome = result("https://user:pass@bitmesra.ac.in/a")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "userinfo_present" in outcome.warnings
    assert "user:pass" not in " ".join(outcome.warnings)


def test_invalid_port_review() -> None:
    outcome = result("https://example.org:notaport/a")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "invalid_port" in outcome.warnings


def test_unsupported_scheme_review() -> None:
    for raw in (
        "mailto:test@example.org",
        "tel:+911234567890",
        "javascript:alert(1)",
        "ftp://example.org/a",
        "data:text/plain;base64,AAAA",
    ):
        outcome = result(raw)
        assert outcome.review_required is True
        assert outcome.normalized_url is None
        assert "unsupported_scheme" in outcome.warnings


def test_control_characters_review() -> None:
    outcome = result("https://bitmesra.ac.in/a\nb")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "control_characters" in outcome.warnings


def test_embedded_absolute_url_review() -> None:
    raw = "https://bitmesra.ac.in/foohttps://bitmesra.ac.in/bar"
    outcome = result(raw)
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "embedded_absolute_url" in outcome.warnings


def test_raw_url_always_preserved_exactly() -> None:
    samples = (
        "",
        "   ",
        " https://bitmesra.ac.in/foo ",
        "HTTPS://WWW.BITMESRA.AC.IN:443/Show_profile/123?cid=1&pid=2#top",
        "mailto:test@example.org",
        "https://bitmesra.ac.in/foohttps://bitmesra.ac.in/bar",
        "https://example.org/path?",
        "BITMESRA.AC.IN/foo",
    )
    for raw in samples:
        assert result(raw).raw_url == raw


def test_normalization_is_deterministic() -> None:
    raw = "HTTPS://WWW.BITMESRA.AC.IN:443/Show_profile/123?cid=1&pid=2#top"
    assert result(raw) == result(raw)


def test_normalization_is_idempotent_on_safe_values() -> None:
    raw = "https://www.bitmesra.ac.in:443/Show_profile/123?cid=1&pid=2"
    once = result(raw)
    assert once.review_required is False
    twice = result(once.normalized_url if once.normalized_url is not None else raw)
    assert twice.normalized_url == once.normalized_url
    assert twice.review_required is False


def test_external_host_normalizes_without_scope_claim() -> None:
    outcome = result("https://EXAMPLE.ORG/Page")
    assert outcome.review_required is False
    assert outcome.normalized_url == "https://example.org/Page"


def test_explicit_empty_query_delimiter_preserved() -> None:
    with_delimiter = result("https://example.org/path?").normalized_url
    assert with_delimiter == "https://example.org/path?"
    without_delimiter = result("https://example.org/path").normalized_url
    assert without_delimiter == "https://example.org/path"
    assert with_delimiter != without_delimiter


def test_root_path_form_not_silently_changed() -> None:
    bare = result("https://bitmesra.ac.in").normalized_url
    slash = result("https://bitmesra.ac.in/").normalized_url
    assert bare == "https://bitmesra.ac.in"
    assert slash == "https://bitmesra.ac.in/"
    assert bare != slash


def test_mixed_transform_evidence_url() -> None:
    raw = "HTTPS://WWW.BITMESRA.AC.IN:443/Show_profile/2041.html?cid=1&pid=2#top"
    outcome = result(raw)
    assert outcome.review_required is False
    assert (
        outcome.normalized_url
        == "https://bitmesra.ac.in/Show_profile/2041.html?cid=1&pid=2"
    )


def test_integration_normalize_then_register(repo: object) -> None:
    repository, _ = repo
    raw = "HTTPS://WWW.BITMESRA.AC.IN:443/Show_profile/2041?cid=1&pid=2#top"
    outcome = normalize_url(raw)
    assert outcome.review_required is False
    assert outcome.normalized_url is not None
    record = repository.register_url(outcome.raw_url, outcome.normalized_url)
    assert record.raw_url == raw
    assert record.normalized_url == outcome.normalized_url
    assert repository.get_url_by_normalized_url(outcome.normalized_url) == record


# ----------------------------------------------------------------------
# Review fixes: empty port delimiter, control/whitespace precedence,
# authority-vs-port error split, host percent case, internal spaces
# ----------------------------------------------------------------------


def test_empty_port_delimiter_preserved_https() -> None:
    outcome = result("https://example.org:/a")
    assert outcome.review_required is False
    assert outcome.normalized_url == "https://example.org:/a"


def test_empty_port_delimiter_preserved_http() -> None:
    outcome = result("http://example.org:/a")
    assert outcome.review_required is False
    assert outcome.normalized_url == "http://example.org:/a"


def test_empty_port_delimiter_preserved_ipv6() -> None:
    outcome = result("https://[::1]:/a")
    assert outcome.review_required is False
    assert outcome.normalized_url == "https://[::1]:/a"


def test_leading_tab_is_control_not_whitespace_repair() -> None:
    outcome = result("\thttps://bitmesra.ac.in/a")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "control_characters" in outcome.warnings
    assert outcome.suggested_repair is None


def test_trailing_newline_is_control_not_whitespace_repair() -> None:
    outcome = result("https://bitmesra.ac.in/a\n")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "control_characters" in outcome.warnings
    assert outcome.suggested_repair is None


def test_trailing_tab_is_control_not_whitespace_repair() -> None:
    outcome = result("https://bitmesra.ac.in/a\t")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "control_characters" in outcome.warnings
    assert outcome.suggested_repair is None


def test_plain_outer_spaces_still_allow_repair() -> None:
    outcome = result(" https://bitmesra.ac.in/foo ")
    assert outcome.warnings == ("outer_whitespace",)
    assert outcome.suggested_repair == "https://bitmesra.ac.in/foo"


def test_unmatched_ipv6_bracket_is_authority_error() -> None:
    outcome = result("https://[::1/a")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "invalid_authority" in outcome.warnings
    assert "invalid_port" not in outcome.warnings


def test_invalid_port_is_still_port_error() -> None:
    outcome = result("https://example.org:notaport/a")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "invalid_port" in outcome.warnings
    assert "invalid_authority" not in outcome.warnings


def test_host_percent_triplet_hex_uppercased() -> None:
    outcome = result("https://%af.example.org/a")
    assert outcome.review_required is False
    assert outcome.normalized_url == "https://%AF.example.org/a"


def test_host_percent_encoding_not_decoded() -> None:
    outcome = result("https://a%62.example.org/a")
    assert outcome.review_required is False
    assert outcome.normalized_url == "https://a%62.example.org/a"
    assert "ab.example.org" not in (outcome.normalized_url or "")


def test_host_percent_case_survives_alias_mapping() -> None:
    outcome = result("https://www.%61itmesra.ac.in/Show_profile/1")
    assert outcome.review_required is False
    assert outcome.normalized_url == "https://www.%61itmesra.ac.in/Show_profile/1"


def test_internal_literal_space_requires_review() -> None:
    outcome = result("https://example.org/a b")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "space_character" in outcome.warnings
    assert outcome.suggested_repair is None


def test_internal_space_in_query_requires_review() -> None:
    outcome = result("https://example.org/a?x=y z")
    assert outcome.review_required is True
    assert outcome.normalized_url is None
    assert "space_character" in outcome.warnings

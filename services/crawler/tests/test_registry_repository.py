"""Repository behaviour tests for the CRAWL-003 URL registry.

Every test uses a unique temporary SQLite database, applies the bundled
migrations, and drives the repository through a managed connection. Timestamps
are supplied explicitly for determinism; no wall-clock ordering or sleeping is
used.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from bit_crawler.db import connect_database, migrate
from bit_crawler.registry import (
    CrawlRun,
    CrawlRunStatus,
    CrawlState,
    DiscoveryRecord,
    DiscoverySourceType,
    RegistryNotFoundError,
    RegistryRepository,
    RegistryValidationError,
    UrlClassification,
    UrlRecord,
)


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


FIXED = datetime(2026, 1, 1, tzinfo=UTC)
EARLY = datetime(2026, 1, 1, tzinfo=UTC)
LATE = datetime(2026, 1, 2, tzinfo=UTC)


def canonical(dt: datetime) -> str:
    """Canonical UTC ISO-8601 text for a timezone-aware datetime."""
    return dt.astimezone(UTC).isoformat()


HOME = "https://bitmesra.ac.in/"
ADMISSIONS = "https://bitmesra.ac.in/admission"

# ----------------------------------------------------------------------
# Crawl runs
# ----------------------------------------------------------------------


def test_create_crawl_run_returns_typed_crawl_run(repo: object) -> None:
    repository, _ = repo
    run = repository.create_crawl_run({"policy": {"rate": 0.5}}, notes="seed run")
    assert isinstance(run, CrawlRun)
    assert run.status is CrawlRunStatus.CREATED
    assert run.config_json == '{"policy":{"rate":0.5}}'
    assert run.notes == "seed run"
    assert run.started_at is None
    assert run.finished_at is None


def test_crawl_run_config_json_serialization_is_deterministic(repo: object) -> None:
    repository, _ = repo
    config = {"host": "bitmesra.ac.in", "rate": 0.5, "live": False}
    first = repository.create_crawl_run(config)
    second = repository.create_crawl_run(config)
    assert first.config_json == second.config_json
    assert first.config_json == '{"host":"bitmesra.ac.in","live":false,"rate":0.5}'


def test_get_crawl_run_round_trips(repo: object) -> None:
    repository, _ = repo
    run = repository.create_crawl_run({"a": 1}, notes="n")
    fetched = repository.get_crawl_run(run.id)
    assert fetched == run


def test_invalid_non_json_config_raises(repo: object) -> None:
    repository, _ = repo
    with pytest.raises(RegistryValidationError):
        repository.create_crawl_run({"broken": object()})  # type: ignore[dict-item]


def test_set_and_read_custom_status_is_supported(repo: object) -> None:
    repository, _ = repo
    run = repository.create_crawl_run({"a": 1}, status=CrawlRunStatus.REVIEW_REQUIRED)
    assert repository.get_crawl_run(run.id).status is CrawlRunStatus.REVIEW_REQUIRED


# ----------------------------------------------------------------------
# URL registration
# ----------------------------------------------------------------------


def test_register_url_inserts_new_url(repo: object) -> None:
    repository, _ = repo
    record = repository.register_url(HOME, HOME, seen_at=FIXED)
    assert isinstance(record, UrlRecord)
    assert record.normalized_url == HOME
    assert record.raw_url == HOME
    assert record.scheme == "https"
    assert record.host == "bitmesra.ac.in"
    assert record.path == "/"
    assert record.crawl_state is CrawlState.PENDING
    assert record.classification is UrlClassification.UNKNOWN


def test_get_url_returns_it(repo: object) -> None:
    repository, _ = repo
    record = repository.register_url(HOME, HOME, seen_at=FIXED)
    assert repository.get_url(record.id) == record


def test_get_url_by_normalized_url_returns_it(repo: object) -> None:
    repository, _ = repo
    record = repository.register_url(HOME, HOME, seen_at=FIXED)
    assert repository.get_url_by_normalized_url(HOME) == record


def test_duplicate_normalized_url_returns_same_id(repo: object) -> None:
    repository, connection = repo
    first = repository.register_url(HOME, HOME, seen_at=FIXED)
    second = repository.register_url(HOME, HOME, seen_at=FIXED)
    assert second.id == first.id
    count = connection.execute(
        "SELECT COUNT(*) FROM urls WHERE normalized_url = ?", (HOME,)
    ).fetchone()[0]
    assert count == 1


def test_duplicate_registration_preserves_original_raw_url(repo: object) -> None:
    repository, _ = repo
    repository.register_url(HOME, HOME, seen_at=FIXED)
    alternate = "https://www.bitmesra.ac.in/"
    later = repository.register_url(alternate, HOME, seen_at=LATE)
    assert later.raw_url == HOME


def test_duplicate_registration_updates_first_seen_at_earliest(
    repo: object,
) -> None:
    repository, _ = repo
    repository.register_url(HOME, HOME, seen_at=LATE)
    record = repository.register_url(HOME, HOME, seen_at=EARLY)
    assert record.first_seen_at == canonical(EARLY)


def test_duplicate_registration_updates_last_seen_at_latest(repo: object) -> None:
    repository, _ = repo
    repository.register_url(HOME, HOME, seen_at=EARLY)
    record = repository.register_url(HOME, HOME, seen_at=LATE)
    assert record.last_seen_at == canonical(LATE)


def test_duplicate_registration_does_not_downgrade_classification(
    repo: object,
) -> None:
    repository, _ = repo
    repository.register_url(
        HOME, HOME, seen_at=FIXED, classification=UrlClassification.PAGE
    )
    record = repository.register_url(HOME, HOME, seen_at=FIXED)
    assert record.classification is UrlClassification.PAGE


def test_register_url_keeps_path_casing(repo: object) -> None:
    repository, _ = repo
    url = "https://bitmesra.ac.in/Show_profile/2041.html"
    record = repository.register_url(url, url, seen_at=FIXED)
    assert record.path == "/Show_profile/2041.html"


# ----------------------------------------------------------------------
# URL validation
# ----------------------------------------------------------------------


def test_empty_raw_url_rejected(repo: object) -> None:
    repository, _ = repo
    with pytest.raises(RegistryValidationError, match="raw_url"):
        repository.register_url("", HOME, seen_at=FIXED)


def test_empty_normalized_url_rejected(repo: object) -> None:
    repository, _ = repo
    with pytest.raises(RegistryValidationError, match="normalized_url"):
        repository.register_url(HOME, "", seen_at=FIXED)


def test_unsupported_scheme_rejected(repo: object) -> None:
    repository, _ = repo
    with pytest.raises(RegistryValidationError, match="scheme"):
        repository.register_url("ftp://x/a", "ftp://x/a", seen_at=FIXED)


def test_missing_hostname_rejected(repo: object) -> None:
    repository, _ = repo
    with pytest.raises(RegistryValidationError, match="hostname"):
        repository.register_url(
            "https:///just-path", "https:///just-path", seen_at=FIXED
        )


def test_userinfo_credentials_rejected(repo: object) -> None:
    repository, _ = repo
    with pytest.raises(RegistryValidationError, match="userinfo"):
        repository.register_url(
            "https://user:pass@bitmesra.ac.in/x",
            "https://user:pass@bitmesra.ac.in/x",
            seen_at=FIXED,
        )


def test_fragment_in_normalized_url_rejected(repo: object) -> None:
    repository, _ = repo
    with pytest.raises(RegistryValidationError, match="fragment"):
        repository.register_url(HOME + "#top", HOME + "#top", seen_at=FIXED)


def test_empty_path_persists_as_slash(repo: object) -> None:
    repository, _ = repo
    record = repository.register_url(HOME, HOME, seen_at=FIXED)
    assert record.path == "/"


def test_query_string_preserved_exactly(repo: object) -> None:
    repository, _ = repo
    url = "https://bitmesra.ac.in/content?cid=1&pid=2&deptid=3"
    record = repository.register_url(url, url, seen_at=FIXED)
    assert record.query == "cid=1&pid=2&deptid=3"


def test_query_not_reordered(repo: object) -> None:
    repository, _ = repo
    url = "https://bitmesra.ac.in/content?z=1&a=2"
    record = repository.register_url(url, url, seen_at=FIXED)
    assert record.query == "z=1&a=2"


def test_parse_must_not_be_normalization(repo: object) -> None:
    # Structural metadata is stored verbatim; alternate hosts are NOT collapsed.
    repository, _ = repo
    with_www = "https://www.bitmesra.ac.in/foo"
    bare = "https://bitmesra.ac.in/foo"
    www_record = repository.register_url(with_www, with_www, seen_at=FIXED)
    bare_record = repository.register_url(bare, bare, seen_at=FIXED)
    assert www_record.id != bare_record.id
    assert www_record.host == "www.bitmesra.ac.in"


# ----------------------------------------------------------------------
# Discovery records
# ----------------------------------------------------------------------


def test_record_discovery_returns_typed_discovery(repo: object) -> None:
    repository, _ = repo
    url = repository.register_url(HOME, HOME, seen_at=FIXED)
    discovery = repository.record_discovery(
        url.id,
        DiscoverySourceType.OFFICIAL_SITEMAP,
        HOME,
        discovered_at=FIXED,
    )
    assert isinstance(discovery, DiscoveryRecord)
    assert discovery.url_id == url.id
    assert discovery.source_type is DiscoverySourceType.OFFICIAL_SITEMAP
    assert discovery.discovered_raw_url == HOME


def test_exact_duplicate_discovery_does_not_create_second_row(
    repo: object,
) -> None:
    repository, _ = repo
    url = repository.register_url(HOME, HOME, seen_at=FIXED)
    first = repository.record_discovery(
        url.id, DiscoverySourceType.OFFICIAL_SITEMAP, HOME, discovered_at=FIXED
    )
    second = repository.record_discovery(
        url.id, DiscoverySourceType.OFFICIAL_SITEMAP, HOME, discovered_at=FIXED
    )
    assert second.id == first.id
    assert len(repository.list_discoveries_for_url(url.id)) == 1


def test_different_source_types_create_separate_discoveries(repo: object) -> None:
    repository, _ = repo
    url = repository.register_url(HOME, HOME, seen_at=FIXED)
    first = repository.record_discovery(
        url.id, DiscoverySourceType.OFFICIAL_SITEMAP, HOME, discovered_at=FIXED
    )
    second = repository.record_discovery(
        url.id, DiscoverySourceType.RECON_OUTLINK_EXPORT, HOME, discovered_at=FIXED
    )
    assert first.id != second.id
    assert len(repository.list_discoveries_for_url(url.id)) == 2


def test_same_url_different_raw_spellings_preserve_both(repo: object) -> None:
    repository, _ = repo
    url = repository.register_url(HOME, HOME, seen_at=FIXED)
    alternate = "https://www.bitmesra.ac.in/"
    first = repository.record_discovery(
        url.id, DiscoverySourceType.OFFICIAL_SITEMAP, HOME, discovered_at=FIXED
    )
    second = repository.record_discovery(
        url.id, DiscoverySourceType.OFFICIAL_SITEMAP, alternate, discovered_at=FIXED
    )
    assertions = {first.discovered_raw_url, second.discovered_raw_url}
    assert assertions == {HOME, alternate}
    assert len(repository.list_discoveries_for_url(url.id)) == 2


def test_parent_child_discovery_relation(repo: object) -> None:
    repository, _ = repo
    parent = repository.register_url(HOME, HOME, seen_at=FIXED)
    child = repository.register_url(ADMISSIONS, ADMISSIONS, seen_at=FIXED)
    discovery = repository.record_discovery(
        child.id,
        DiscoverySourceType.CRAWLER_INTERNAL_LINK,
        ADMISSIONS,
        parent_url_id=parent.id,
        discovered_at=FIXED,
    )
    assert discovery.parent_url_id == parent.id
    assert repository.get_discovery(discovery.id).parent_url_id == parent.id


def test_list_discoveries_for_url_is_deterministic(repo: object) -> None:
    repository, _ = repo
    url = repository.register_url(HOME, HOME, seen_at=FIXED)
    first = repository.record_discovery(
        url.id, DiscoverySourceType.OFFICIAL_SITEMAP, HOME, discovered_at=EARLY
    )
    second = repository.record_discovery(
        url.id, DiscoverySourceType.RECON_OUTLINK_EXPORT, HOME, discovered_at=LATE
    )
    listed = repository.list_discoveries_for_url(url.id)
    assert [d.id for d in listed] == [first.id, second.id]


def test_list_discoveries_empty_for_unknown_id(repo: object) -> None:
    repository, _ = repo
    assert repository.list_discoveries_for_url(123456) == []


def test_duplicate_discovery_preserves_original_discovered_at(repo: object) -> None:
    repository, _ = repo
    url = repository.register_url(HOME, HOME, seen_at=FIXED)
    first = repository.record_discovery(
        url.id, DiscoverySourceType.OFFICIAL_SITEMAP, HOME, discovered_at=EARLY
    )
    second = repository.record_discovery(
        url.id, DiscoverySourceType.OFFICIAL_SITEMAP, HOME, discovered_at=LATE
    )
    assert second.id == first.id
    assert second.discovered_at == canonical(EARLY)


def test_discovery_preserves_crawl_run_partitioning(repo: object) -> None:
    repository, _ = repo
    url = repository.register_url(HOME, HOME, seen_at=FIXED)
    run_a = repository.create_crawl_run({"a": 1})
    run_b = repository.create_crawl_run({"b": 2})
    first = repository.record_discovery(
        url.id,
        DiscoverySourceType.OFFICIAL_SITEMAP,
        HOME,
        crawl_run_id=run_a.id,
        discovered_at=FIXED,
    )
    second = repository.record_discovery(
        url.id,
        DiscoverySourceType.OFFICIAL_SITEMAP,
        HOME,
        crawl_run_id=run_b.id,
        discovered_at=FIXED,
    )
    assert first.id != second.id


# ----------------------------------------------------------------------
# Provenance safety: many sources, one identity
# ----------------------------------------------------------------------


def test_one_normalized_url_preserves_all_discovery_sources(repo: object) -> None:
    repository, _ = repo
    identity = "https://bitmesra.ac.in/content/12699"
    repository.register_url(identity, identity, seen_at=FIXED)
    url = repository.get_url_by_normalized_url(identity)

    repository.record_discovery(
        url.id, DiscoverySourceType.OFFICIAL_SITEMAP, identity, discovered_at=EARLY
    )
    repository.record_discovery(
        url.id,
        DiscoverySourceType.RECON_OUTLINK_EXPORT,
        identity,
        discovered_at=EARLY,
    )
    repository.record_discovery(
        url.id,
        DiscoverySourceType.CRAWLER_INTERNAL_LINK,
        identity,
        discovered_at=EARLY,
    )

    discovered = repository.list_discoveries_for_url(url.id)
    source_types = {d.source_type for d in discovered}
    assert source_types == {
        DiscoverySourceType.OFFICIAL_SITEMAP,
        DiscoverySourceType.RECON_OUTLINK_EXPORT,
        DiscoverySourceType.CRAWLER_INTERNAL_LINK,
    }
    assert {d.url_id for d in discovered} == {url.id}


# ----------------------------------------------------------------------
# Not-found behaviour
# ----------------------------------------------------------------------


def test_not_found_url_lookup_raises(repo: object) -> None:
    repository, _ = repo
    with pytest.raises(RegistryNotFoundError):
        repository.get_url(123456)
    with pytest.raises(RegistryNotFoundError):
        repository.get_url_by_normalized_url("https://bitmesra.ac.in/absent")


def test_not_found_crawl_run_raises(repo: object) -> None:
    repository, _ = repo
    with pytest.raises(RegistryNotFoundError):
        repository.get_crawl_run(123456)


def test_not_found_discovery_raises(repo: object) -> None:
    repository, _ = repo
    with pytest.raises(RegistryNotFoundError):
        repository.get_discovery(123456)


# ----------------------------------------------------------------------
# Canonical UTC timestamp policy
# ----------------------------------------------------------------------


def test_aware_utc_datetime_is_accepted_and_persisted(repo: object) -> None:
    repository, _ = repo
    record = repository.register_url(HOME, HOME, seen_at=FIXED)
    assert record.first_seen_at == canonical(FIXED)
    assert record.last_seen_at == canonical(FIXED)


def test_aware_non_utc_datetime_is_normalized_to_utc(repo: object) -> None:
    repository, _ = repo
    shifted = datetime(
        2026, 1, 1, 5, 30, tzinfo=timezone(timedelta(hours=5, minutes=30))
    )
    record = repository.register_url(HOME, HOME, seen_at=shifted)
    assert record.first_seen_at == "2026-01-01T00:00:00+00:00"


def test_naive_datetime_is_rejected_for_url(repo: object) -> None:
    repository, _ = repo
    with pytest.raises(RegistryValidationError, match="timezone-aware"):
        repository.register_url(HOME, HOME, seen_at=datetime(2026, 1, 1))


def test_first_seen_at_is_chronological_not_textual(repo: object) -> None:
    repository, _ = repo
    later_instant = datetime(2026, 1, 1, 12, tzinfo=timezone(timedelta(hours=-5)))
    earlier_instant = datetime(2026, 1, 1, 13, tzinfo=timezone(timedelta(hours=2)))
    assert "2026-01-01T13:00:00+02:00" > "2026-01-01T12:00:00-05:00"
    repository.register_url(HOME, HOME, seen_at=later_instant)
    record = repository.register_url(HOME, HOME, seen_at=earlier_instant)
    assert record.first_seen_at == "2026-01-01T11:00:00+00:00"
    assert record.last_seen_at == "2026-01-01T17:00:00+00:00"


def test_last_seen_at_is_chronological_not_textual(repo: object) -> None:
    repository, _ = repo
    earlier_instant = datetime(2026, 1, 1, 13, tzinfo=timezone(timedelta(hours=2)))
    later_instant = datetime(2026, 1, 1, 12, tzinfo=timezone(timedelta(hours=-5)))
    repository.register_url(HOME, HOME, seen_at=earlier_instant)
    record = repository.register_url(HOME, HOME, seen_at=later_instant)
    assert record.first_seen_at == "2026-01-01T11:00:00+00:00"
    assert record.last_seen_at == "2026-01-01T17:00:00+00:00"


def test_duplicate_registration_keeps_earliest_and_latest_across_offsets(
    repo: object,
) -> None:
    repository, _ = repo
    earliest = datetime(2026, 1, 1, tzinfo=UTC)
    latest = datetime(2026, 1, 2, 3, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    repository.register_url(HOME, HOME, seen_at=latest)
    record = repository.register_url(HOME, HOME, seen_at=earliest)
    assert record.first_seen_at == canonical(earliest)
    assert record.last_seen_at == canonical(latest)


def test_discovery_timestamp_is_canonicalized_to_utc(repo: object) -> None:
    repository, _ = repo
    url = repository.register_url(HOME, HOME, seen_at=FIXED)
    shifted = datetime(
        2026, 1, 1, 5, 30, tzinfo=timezone(timedelta(hours=5, minutes=30))
    )
    discovery = repository.record_discovery(
        url.id, DiscoverySourceType.OFFICIAL_SITEMAP, HOME, discovered_at=shifted
    )
    assert discovery.discovered_at == "2026-01-01T00:00:00+00:00"


def test_naive_datetime_is_rejected_for_discovery(repo: object) -> None:
    repository, _ = repo
    url = repository.register_url(HOME, HOME, seen_at=FIXED)
    with pytest.raises(RegistryValidationError, match="timezone-aware"):
        repository.record_discovery(
            url.id,
            DiscoverySourceType.OFFICIAL_SITEMAP,
            HOME,
            discovered_at=datetime(2026, 1, 1),
        )


def test_generated_timestamps_are_aware_utc_canonical_text(repo: object) -> None:
    repository, _ = repo
    run = repository.create_crawl_run({"a": 1})
    parsed = datetime.fromisoformat(run.created_at)
    assert parsed.tzinfo is not None
    assert run.created_at.endswith("+00:00")
    record = repository.register_url(HOME, HOME)
    assert record.first_seen_at.endswith("+00:00")
    discovery = repository.record_discovery(
        record.id, DiscoverySourceType.OFFICIAL_SITEMAP, HOME
    )
    assert discovery.discovered_at.endswith("+00:00")

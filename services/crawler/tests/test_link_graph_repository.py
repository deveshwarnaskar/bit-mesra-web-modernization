"""Tests for deterministic link-graph persistence (CRAWL-012)."""

from __future__ import annotations

import shutil
import sqlite3
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from bit_crawler.db import connect_database, migrate
from bit_crawler.db.migrations import bundled_migrations_dir
from bit_crawler.link_graph import (
    LinkGraphNotFoundError,
    LinkGraphRepository,
    LinkGraphValidationError,
    LinkRecord,
)
from bit_crawler.links import ExtractedLink
from bit_crawler.registry import RegistryRepository

FIXED = datetime(2026, 9, 26, 12, 0, tzinfo=UTC)
SOURCE = "https://bitmesra.ac.in/department/cse"
DEST = "https://bitmesra.ac.in/Show_Profile?cid=1&deptid=2"


@pytest.fixture
def repository(
    tmp_path: Path,
) -> tuple[LinkGraphRepository, RegistryRepository, sqlite3.Connection]:
    database = tmp_path / "links.db"
    migrate(database)
    connection = connect_database(database)
    graph = LinkGraphRepository(connection)
    registry = RegistryRepository(connection)
    try:
        yield graph, registry, connection
    finally:
        connection.close()


def make_link(
    *,
    raw_href: str = "/Show_Profile?cid=1&deptid=2#Bio",
    anchor_text: str | None = "Faculty Profile",
    rel: tuple[str, ...] = ("NOFOLLOW", "NoOpener"),
    target: str | None = "_blank",
) -> ExtractedLink:
    return ExtractedLink(
        source_url=SOURCE,
        raw_href=raw_href,
        resolved_destination=DEST,
        anchor_text=anchor_text,  # type: ignore[arg-type]
        rel=rel,
        target=target,
    )


def register_pair(registry: RegistryRepository) -> tuple[int, int]:
    source = registry.register_url(SOURCE, SOURCE, seen_at=FIXED)
    dest = registry.register_url(DEST, DEST, seen_at=FIXED)
    return source.id, dest.id


def test_fresh_migration_creates_link_graph(tmp_path: Path) -> None:
    database = tmp_path / "fresh.db"
    result = migrate(database)
    assert result.current_version == 3
    assert result.applied_versions == (1, 2, 3)


def test_database_at_version_2_upgrades_to_3(tmp_path: Path) -> None:
    prior = tmp_path / "prior"
    prior.mkdir()
    bundled = bundled_migrations_dir()
    shutil.copy2(bundled / "0001_schema_migrations.sql", prior)
    shutil.copy2(bundled / "0002_core_url_registry.sql", prior)
    database = tmp_path / "upgrade.db"
    first = migrate(database, migrations_dir=prior)
    assert first.current_version == 2
    second = migrate(database)
    assert second.previous_version == 2
    assert second.current_version == 3
    assert second.applied_versions == (3,)


def test_second_migrate_call_is_idempotent(tmp_path: Path) -> None:
    database = tmp_path / "idempotent.db"
    migrate(database)
    second = migrate(database)
    assert second.previous_version == 3
    assert second.current_version == 3
    assert second.applied_versions == ()


def test_record_link_round_trips_evidence(repository: object) -> None:
    graph, registry, _ = repository
    source_id, dest_id = register_pair(registry)
    record = graph.record_link(
        source_id,
        make_link(),
        destination_url_id=dest_id,
        is_internal=True,
        discovered_at=FIXED,
    )
    assert isinstance(record, LinkRecord)
    assert record.destination_raw == "/Show_Profile?cid=1&deptid=2#Bio"
    assert record.destination_url_id == dest_id
    assert record.anchor_text == "Faculty Profile"
    assert record.rel == ("NOFOLLOW", "NoOpener")
    assert record.target == "_blank"
    assert record.is_internal is True
    assert record.discovered_at == FIXED.isoformat()


def test_raw_href_case_query_fragment_and_encoding_preserved(
    repository: object,
) -> None:
    graph, registry, _ = repository
    source_id, _ = register_pair(registry)
    raw = "/Show_Profile?cid=ABC%2F123&deptid=2#Bio"
    record = graph.record_link(
        source_id,
        make_link(raw_href=raw),
        destination_url_id=None,
        is_internal=True,
        discovered_at=FIXED,
    )
    assert record.destination_raw == raw


def test_rel_serialization_is_canonical_and_exact(repository: object) -> None:
    graph, registry, connection = repository
    source_id, _ = register_pair(registry)
    record = graph.record_link(
        source_id,
        make_link(rel=("NOFOLLOW", "NoOpener", "नमस्ते")),
        destination_url_id=None,
        is_internal=False,
        discovered_at=FIXED,
    )
    stored = connection.execute(
        "SELECT rel FROM links WHERE id = ?", (record.id,)
    ).fetchone()[0]
    assert stored == '["NOFOLLOW","NoOpener","नमस्ते"]'
    assert graph.get_link(record.id).rel == ("NOFOLLOW", "NoOpener", "नमस्ते")


def test_empty_rel_round_trips(repository: object) -> None:
    graph, registry, connection = repository
    source_id, _ = register_pair(registry)
    record = graph.record_link(
        source_id,
        make_link(rel=()),
        destination_url_id=None,
        is_internal=False,
        discovered_at=FIXED,
    )
    stored = connection.execute(
        "SELECT rel FROM links WHERE id = ?", (record.id,)
    ).fetchone()[0]
    assert stored == "[]"
    assert record.rel == ()


def test_nullable_destination_target_and_anchor(repository: object) -> None:
    graph, registry, _ = repository
    source_id, _ = register_pair(registry)
    record = graph.record_link(
        source_id,
        make_link(anchor_text=None, target=None, rel=()),
        destination_url_id=None,
        is_internal=False,
        discovered_at=FIXED,
    )
    assert record.destination_url_id is None
    assert record.anchor_text is None
    assert record.target is None


@pytest.mark.parametrize("internal", [True, False])
def test_internal_flag_round_trips(repository: object, internal: bool) -> None:
    graph, registry, _ = repository
    source_id, _ = register_pair(registry)
    record = graph.record_link(
        source_id,
        make_link(),
        destination_url_id=None,
        is_internal=internal,
        discovered_at=FIXED,
    )
    assert record.is_internal is internal


def test_timestamp_normalized_to_utc(repository: object) -> None:
    graph, registry, _ = repository
    source_id, _ = register_pair(registry)
    ist = timezone(timedelta(hours=5, minutes=30))
    observed = datetime(2026, 9, 26, 17, 30, tzinfo=ist)
    record = graph.record_link(
        source_id,
        make_link(),
        destination_url_id=None,
        is_internal=True,
        discovered_at=observed,
    )
    assert record.discovered_at == "2026-09-26T12:00:00+00:00"


def test_naive_timestamp_rejected(repository: object) -> None:
    graph, registry, _ = repository
    source_id, _ = register_pair(registry)
    with pytest.raises(LinkGraphValidationError, match="timezone-aware"):
        graph.record_link(
            source_id,
            make_link(),
            destination_url_id=None,
            is_internal=True,
            discovered_at=datetime(2026, 9, 26, 12, 0),
        )


@pytest.mark.parametrize("bad", [1, 0, "true", None])
def test_is_internal_must_be_bool(repository: object, bad: object) -> None:
    graph, registry, _ = repository
    source_id, _ = register_pair(registry)
    with pytest.raises(LinkGraphValidationError, match="bool"):
        graph.record_link(
            source_id,
            make_link(),
            destination_url_id=None,
            is_internal=bad,  # type: ignore[arg-type]
            discovered_at=FIXED,
        )


def test_missing_source_rejected(repository: object) -> None:
    graph, _, _ = repository
    with pytest.raises(LinkGraphNotFoundError, match="source_url_id"):
        graph.record_link(
            99999,
            make_link(),
            destination_url_id=None,
            is_internal=True,
            discovered_at=FIXED,
        )


def test_missing_destination_rejected(repository: object) -> None:
    graph, registry, _ = repository
    source_id, _ = register_pair(registry)
    with pytest.raises(LinkGraphNotFoundError, match="destination_url_id"):
        graph.record_link(
            source_id,
            make_link(),
            destination_url_id=99999,
            is_internal=True,
            discovered_at=FIXED,
        )


def test_duplicate_identical_observations_are_preserved(repository: object) -> None:
    graph, registry, connection = repository
    source_id, _ = register_pair(registry)
    first = graph.record_link(
        source_id,
        make_link(),
        destination_url_id=None,
        is_internal=True,
        discovered_at=FIXED,
    )
    second = graph.record_link(
        source_id,
        make_link(),
        destination_url_id=None,
        is_internal=True,
        discovered_at=FIXED,
    )
    assert first.id != second.id
    assert connection.execute("SELECT COUNT(*) FROM links").fetchone()[0] == 2


def test_list_links_for_source_is_stable_id_order(repository: object) -> None:
    graph, registry, _ = repository
    source_id, _ = register_pair(registry)
    ids = [
        graph.record_link(
            source_id,
            make_link(raw_href=f"/{name}"),
            destination_url_id=None,
            is_internal=True,
            discovered_at=FIXED,
        ).id
        for name in ("third", "first", "second")
    ]
    assert [record.id for record in graph.list_links_for_source(source_id)] == ids


def test_get_and_list_missing_records_are_typed(repository: object) -> None:
    graph, _, _ = repository
    with pytest.raises(LinkGraphNotFoundError):
        graph.get_link(99999)
    with pytest.raises(LinkGraphNotFoundError):
        graph.list_links_for_source(99999)


def test_database_fk_enforcement(repository: object) -> None:
    _, registry, connection = repository
    source_id, _ = register_pair(registry)
    sql = (
        "INSERT INTO links (source_url_id, destination_raw, destination_url_id, "
        "anchor_text, rel, target, is_internal, discovered_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
    )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            sql, (99999, "/x", None, "x", "[]", None, 1, FIXED.isoformat())
        )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            sql, (source_id, "/x", 99999, "x", "[]", None, 1, FIXED.isoformat())
        )


def test_no_network_modules_needed_by_repository() -> None:
    import bit_crawler.link_graph.repository as module

    source = Path(module.__file__).read_text(encoding="utf-8")
    assert "httpx" not in source
    assert "requests" not in source
    assert "urllib.request" not in source
    assert "socket" not in source


def test_record_link_with_explicit_fields(repository: object) -> None:
    graph, registry, _ = repository
    source_id, dest_id = register_pair(registry)
    record = graph.record_link(
        source_id,
        destination_raw="/manual/path?q=1#top",
        destination_url_id=dest_id,
        anchor_text="Manual Link",
        rel=("nofollow", "ugc"),
        target="_self",
        is_internal=True,
        discovered_at=FIXED,
    )
    assert record.destination_raw == "/manual/path?q=1#top"
    assert record.destination_url_id == dest_id
    assert record.anchor_text == "Manual Link"
    assert record.rel == ("nofollow", "ugc")
    assert record.target == "_self"
    assert record.is_internal is True
    assert record.discovered_at == FIXED.isoformat()


def test_record_link_requires_link_or_destination_raw(repository: object) -> None:
    graph, registry, _ = repository
    source_id, _ = register_pair(registry)
    with pytest.raises(
        LinkGraphValidationError, match="either link or destination_raw"
    ):
        graph.record_link(
            source_id,
            is_internal=True,
            discovered_at=FIXED,
        )


def test_record_link_mismatched_destination_raw_rejected(repository: object) -> None:
    graph, registry, _ = repository
    source_id, _ = register_pair(registry)
    with pytest.raises(LinkGraphValidationError, match="destination_raw must match"):
        graph.record_link(
            source_id,
            make_link(raw_href="/expected"),
            destination_raw="/different",
            destination_url_id=None,
            is_internal=True,
            discovered_at=FIXED,
        )


def test_null_rel_in_db_deserializes_to_empty_tuple(repository: object) -> None:
    graph, registry, connection = repository
    source_id, _ = register_pair(registry)
    cursor = connection.execute(
        "INSERT INTO links (source_url_id, destination_raw, destination_url_id, "
        "anchor_text, rel, target, is_internal, discovered_at) "
        "VALUES (?, ?, NULL, NULL, NULL, NULL, 1, ?)",
        (source_id, "/null_rel", FIXED.isoformat()),
    )
    link_id = int(cursor.lastrowid)
    record = graph.get_link(link_id)
    assert record.rel == ()
    assert record.anchor_text is None
    assert record.target is None


def test_invalid_destination_url_id_type_rejected(repository: object) -> None:
    graph, registry, _ = repository
    source_id, _ = register_pair(registry)
    with pytest.raises(LinkGraphValidationError, match="destination_url_id"):
        graph.record_link(
            source_id,
            make_link(),
            destination_url_id=-1,
            is_internal=True,
            discovered_at=FIXED,
        )

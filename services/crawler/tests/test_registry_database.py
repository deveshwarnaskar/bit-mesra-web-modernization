"""Database-level equality tests for the CRAWL-003 registry schema.

These tests apply the bundled migrations to temporary SQLite databases and
assert the durable shape: tables, indexes, CHECK constraints, foreign keys, and
the one-url-per-identity uniqueness guarantees. Network access is never used.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from bit_crawler.db import managed_connection, migrate


@pytest.fixture
def schema_db(tmp_path: Path) -> Path:
    """A database migrated to the latest bundled schema (versions 1 to 3)."""
    database = tmp_path / "registry.db"
    migrate(database)
    return database


def test_bundled_migrations_apply_versions_1_to_3(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        versions = [
            row[0]
            for row in connection.execute(
                "SELECT version FROM schema_migrations ORDER BY version"
            )
        ]
    assert versions == [1, 2, 3]


def test_crawl_runs_table_exists(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        assert _table_exists(connection, "crawl_runs")


def test_urls_table_exists(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        assert _table_exists(connection, "urls")


def test_discoveries_table_exists(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        assert _table_exists(connection, "discoveries")


def test_required_indexes_exist(schema_db: Path) -> None:
    expected = {
        "idx_urls_host",
        "idx_urls_path",
        "idx_urls_classification",
        "idx_urls_crawl_state",
        "idx_urls_http_status",
        "idx_discoveries_url_id",
        "idx_discoveries_parent_url_id",
        "idx_discoveries_crawl_run_id",
        "idx_discoveries_source_type",
        "idx_discoveries_unique_event",
    }
    with managed_connection(schema_db) as connection:
        index_names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index'"
            )
        }
    assert expected <= index_names


def test_foreign_keys_are_enabled(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        pragma = connection.execute("PRAGMA foreign_keys").fetchone()[0]
    assert pragma == 1


def test_invalid_crawl_run_status_rejected(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO crawl_runs (created_at, status, config_json) "
                "VALUES ('2026-01-01T00:00:00Z', 'exploding', '{}')"
            )


def test_invalid_url_classification_rejected(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            _insert_url(connection, classification="not_a_classification")


def test_invalid_crawl_state_rejected(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            _insert_url(connection, crawl_state="mid_air")


def test_invalid_discovery_source_type_rejected(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        url_id = _insert_url(connection)
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO discoveries (url_id, source_type, "
                "discovered_raw_url, discovered_at) "
                "VALUES (?, 'telepathy', 'https://bitmesra.ac.in/a', "
                "'2026-01-01T00:00:00Z')",
                (url_id,),
            )


def test_negative_fetch_count_rejected(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            _insert_url(connection, fetch_count=-1)


def test_invalid_http_status_rejected(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            _insert_url(connection, http_status=42)


def test_null_http_status_allowed(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        url_id = _insert_url(connection, http_status=None)
        row = connection.execute(
            "SELECT http_status FROM urls WHERE id = ?", (url_id,)
        ).fetchone()
    assert row[0] is None


def test_duplicate_normalized_url_cannot_create_duplicate_rows(
    schema_db: Path,
) -> None:
    with managed_connection(schema_db) as connection:
        first = _insert_url(connection, normalized_url="https://bitmesra.ac.in/home")
        with pytest.raises(sqlite3.IntegrityError):
            _insert_url(connection, normalized_url="https://bitmesra.ac.in/home")
        count = connection.execute(
            "SELECT COUNT(*) FROM urls WHERE normalized_url = ?",
            ("https://bitmesra.ac.in/home",),
        ).fetchone()[0]
    assert first is not None
    assert count == 1


def test_discoveries_cannot_reference_nonexistent_url(schema_db: Path) -> None:
    with managed_connection(schema_db) as connection:
        assert _max_url_id(connection) is None
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO discoveries (url_id, source_type, "
                "discovered_raw_url, discovered_at) "
                "VALUES (999999, 'official_sitemap', "
                "'https://bitmesra.ac.in/x', '2026-01-01T00:00:00Z')"
            )


def test_discoveries_cannot_reference_nonexistent_crawl_run(
    schema_db: Path,
) -> None:
    with managed_connection(schema_db) as connection:
        url_id = _insert_url(connection)
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO discoveries (url_id, crawl_run_id, source_type, "
                "discovered_raw_url, discovered_at) "
                "VALUES (?, 999999, 'official_sitemap', "
                "'https://bitmesra.ac.in/x', '2026-01-01T00:00:00Z')",
                (url_id,),
            )


def test_discoveries_cannot_reference_nonexistent_parent_url(
    schema_db: Path,
) -> None:
    with managed_connection(schema_db) as connection:
        url_id = _insert_url(connection, normalized_url="https://bitmesra.ac.in/child")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO discoveries (url_id, source_type, source_ref, "
                "parent_url_id, discovered_raw_url, discovered_at) "
                "VALUES (?, 'crawler_internal_link', 'https://x', 999999, "
                "'https://bitmesra.ac.in/child', '2026-01-01T00:00:00Z')",
                (url_id,),
            )
    assert url_id is not None


def test_exact_duplicate_discovery_rejected_at_database_level(
    schema_db: Path,
) -> None:
    with managed_connection(schema_db) as connection:
        url_id = _insert_url(connection)
        crawl_run_id = connection.execute(
            "INSERT INTO crawl_runs (created_at, status, config_json) "
            "VALUES ('2026-01-01T00:00:00Z', 'created', '{}')"
        ).lastrowid
        connection.execute(
            "INSERT INTO discoveries (url_id, crawl_run_id, source_type, "
            "source_ref, parent_url_id, discovered_raw_url, discovered_at) "
            "VALUES (?, ?, 'official_sitemap', '', NULL, "
            "'https://bitmesra.ac.in/a', '2026-01-01T00:00:00Z')",
            (url_id, crawl_run_id),
        )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO discoveries (url_id, crawl_run_id, source_type, "
                "source_ref, parent_url_id, discovered_raw_url, discovered_at) "
                "VALUES (?, ?, 'official_sitemap', '', NULL, "
                "'https://bitmesra.ac.in/a', '2026-01-01T00:00:00Z')",
                (url_id, crawl_run_id),
            )


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    row = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    return row is not None


def _max_url_id(connection: sqlite3.Connection) -> int | None:
    row = connection.execute("SELECT MAX(id) FROM urls").fetchone()
    return row[0]


def _insert_url(
    connection: sqlite3.Connection,
    *,
    normalized_url: str = "https://bitmesra.ac.in/page",
    classification: str = "page",
    crawl_state: str = "pending",
    http_status: int | None = 200,
    fetch_count: int = 0,
) -> int:
    cursor = connection.execute(
        "INSERT INTO urls (raw_url, normalized_url, scheme, host, path, "
        "query, classification, crawl_state, http_status, fetch_count, "
        "first_seen_at, last_seen_at) "
        "VALUES (?, ?, 'https', 'bitmesra.ac.in', '/page', '', ?, ?, ?, ?, "
        "'2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
        (
            normalized_url,
            normalized_url,
            classification,
            crawl_state,
            http_status,
            fetch_count,
        ),
    )
    assert cursor.lastrowid is not None
    return int(cursor.lastrowid)

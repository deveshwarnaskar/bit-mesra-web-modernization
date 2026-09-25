"""Tests for the SQLite migration runner (CRAWL-002).

All tests use temporary databases and temporary migration directories. No
network access and no module-global connection state are used.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from bit_crawler.db import (
    Migration,
    MigrationDiscoveryError,
    MigrationError,
    MigrationIntegrityError,
    connect_database,
    discover_migrations,
    managed_connection,
    migrate,
)

BOOTSTRAP_SQL = """CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    checksum TEXT NOT NULL,
    applied_at TEXT NOT NULL
);
"""


def write_migration(directory: Path, version: int, name: str, sql: str) -> Path:
    path = directory / f"{version:04d}_{name}.sql"
    path.write_text(sql, encoding="utf-8")
    return path


def write_bootstrap(directory: Path, *extra: str) -> Path:
    return write_migration(
        directory, 1, "schema_migrations", BOOTSTRAP_SQL + "".join(extra)
    )


@pytest.fixture
def migrations_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "migrations"
    directory.mkdir()
    return directory


def test_fresh_database_initializes(tmp_path: Path) -> None:
    database = tmp_path / "crawler.db"
    result = migrate(database)
    assert result.applied_versions == (1, 2, 3)
    assert result.current_version == 3


def test_migration_table_exists_after_first_run(tmp_path: Path) -> None:
    database = tmp_path / "crawler.db"
    migrate(database)
    with managed_connection(database) as connection:
        row = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' "
            "AND name = 'schema_migrations'"
        ).fetchone()
    assert row is not None


def test_first_migration_applies_exactly_once(
    tmp_path: Path, migrations_dir: Path
) -> None:
    database = tmp_path / "crawler.db"
    write_bootstrap(migrations_dir)
    result = migrate(database, migrations_dir=migrations_dir)
    assert result.applied_versions == (1,)
    assert result.current_version == 1
    with managed_connection(database) as connection:
        count = connection.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[
            0
        ]
    assert count == 1


def test_second_migrate_call_applies_nothing(
    tmp_path: Path, migrations_dir: Path
) -> None:
    database = tmp_path / "crawler.db"
    write_bootstrap(migrations_dir)
    first = migrate(database, migrations_dir=migrations_dir)
    second = migrate(database, migrations_dir=migrations_dir)
    assert first.applied_versions == (1,)
    assert second.applied_versions == ()
    assert second.previous_version == first.current_version == 1
    with managed_connection(database) as connection:
        count = connection.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[
            0
        ]
    assert count == 1


def test_migrations_execute_in_numeric_order(
    tmp_path: Path, migrations_dir: Path
) -> None:
    database = tmp_path / "crawler.db"
    write_bootstrap(
        migrations_dir,
        "CREATE TABLE t1 (id INTEGER);",
    )
    write_migration(migrations_dir, 2, "second", "CREATE TABLE t2 (id INTEGER);")
    write_migration(migrations_dir, 3, "third", "CREATE TABLE t3 (id INTEGER);")
    result = migrate(database, migrations_dir=migrations_dir)
    assert result.applied_versions == (1, 2, 3)
    assert result.current_version == 3
    with managed_connection(database) as connection:
        applied_versions = [
            row[0]
            for row in connection.execute(
                "SELECT version FROM schema_migrations ORDER BY version"
            )
        ]
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
    assert applied_versions == [1, 2, 3]
    assert {"t1", "t2", "t3"} <= tables


def test_malformed_migration_filename_rejected(migrations_dir: Path) -> None:
    (migrations_dir / "bad_name.sql").write_text("SELECT 1;", encoding="utf-8")
    with pytest.raises(MigrationDiscoveryError, match="malformed migration filename"):
        migrate(Path("/tmp/does-not-matter.db"), migrations_dir=migrations_dir)


def test_duplicate_migration_version_rejected(
    tmp_path: Path, migrations_dir: Path
) -> None:
    write_bootstrap(migrations_dir)
    write_migration(migrations_dir, 1, "duplicate", BOOTSTRAP_SQL)
    database = tmp_path / "crawler.db"
    with pytest.raises(MigrationDiscoveryError, match="duplicate migration version"):
        migrate(database, migrations_dir=migrations_dir)


def test_changed_checksum_of_applied_migration_raises(
    tmp_path: Path, migrations_dir: Path
) -> None:
    database = tmp_path / "crawler.db"
    bootstrap = write_bootstrap(migrations_dir)
    migrate(database, migrations_dir=migrations_dir)
    bootstrap.write_text(BOOTSTRAP_SQL + "/* tampered */\n", encoding="utf-8")
    with pytest.raises(MigrationIntegrityError, match="checksum mismatch"):
        migrate(database, migrations_dir=migrations_dir)


def test_failing_migration_rolls_back(tmp_path: Path, migrations_dir: Path) -> None:
    database = tmp_path / "crawler.db"
    write_bootstrap(migrations_dir, "CREATE TABLE keep (id INTEGER);")
    write_migration(
        migrations_dir,
        2,
        "broken",
        "CREATE TABLE half_done (id INTEGER);\nTHIS IS NOT SQL;\n",
    )
    with pytest.raises(MigrationError):
        migrate(database, migrations_dir=migrations_dir)
    with managed_connection(database) as connection:
        applied_versions = [
            row[0]
            for row in connection.execute(
                "SELECT version FROM schema_migrations ORDER BY version"
            )
        ]
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
    assert applied_versions == [1]
    assert "half_done" not in tables
    assert "keep" in tables


def test_failed_migration_not_recorded(tmp_path: Path, migrations_dir: Path) -> None:
    database = tmp_path / "crawler.db"
    write_bootstrap(migrations_dir)
    write_migration(migrations_dir, 2, "broken", "THIS IS NOT SQL;\n")
    with pytest.raises(MigrationError):
        migrate(database, migrations_dir=migrations_dir)
    with managed_connection(database) as connection:
        versions = [
            row[0]
            for row in connection.execute("SELECT version FROM schema_migrations")
        ]
    assert versions == [1]


def test_foreign_keys_are_enabled(tmp_path: Path) -> None:
    database = tmp_path / "fk.db"
    with managed_connection(database) as connection:
        pragma = connection.execute("PRAGMA foreign_keys").fetchone()[0]
        assert pragma == 1


def test_foreign_key_violation_is_enforced(tmp_path: Path) -> None:
    database = tmp_path / "fk_enforced.db"
    with managed_connection(database) as connection:
        connection.execute("CREATE TABLE parent (id INTEGER PRIMARY KEY)")
        connection.execute(
            "CREATE TABLE child (id INTEGER PRIMARY KEY, parent_id INTEGER "
            "REFERENCES parent(id))"
        )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO child (id, parent_id) VALUES (1, 99)")


def test_connections_use_no_global_state(tmp_path: Path) -> None:
    first = tmp_path / "first.db"
    second = tmp_path / "second.db"
    with managed_connection(first) as conn_a, managed_connection(second) as conn_b:
        assert conn_a is not conn_b
        conn_a.execute("CREATE TABLE only_first (id INTEGER)")
        has_table = conn_b.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' "
            "AND name = 'only_first'"
        ).fetchone()
        assert has_table is None
        assert conn_a.execute("SELECT count(*) FROM sqlite_master").fetchone()[0] > 0


def test_connect_database_returns_ready_connection(tmp_path: Path) -> None:
    database = tmp_path / "direct.db"
    connection = connect_database(database)
    try:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    finally:
        connection.close()


def test_discover_migrations_sorted(migrations_dir: Path) -> None:
    write_migration(migrations_dir, 3, "third", "SELECT 3;")
    write_migration(migrations_dir, 1, "first", "SELECT 1;")
    write_migration(migrations_dir, 2, "second", "SELECT 2;")
    migrations = discover_migrations(migrations_dir)
    assert [m.version for m in migrations] == [1, 2, 3]
    assert all(isinstance(m, Migration) for m in migrations)
    assert all(m.checksum and m.name and m.filename for m in migrations)


def test_missing_migrations_directory_rejected(tmp_path: Path) -> None:
    with pytest.raises(MigrationDiscoveryError, match="does not exist"):
        discover_migrations(tmp_path / "nope")


def test_migration_sequence_starting_at_2_rejected(
    tmp_path: Path, migrations_dir: Path
) -> None:
    database = tmp_path / "crawler.db"
    write_migration(migrations_dir, 2, "second", "SELECT 2;")
    with pytest.raises(MigrationDiscoveryError, match="contiguous starting at 1"):
        migrate(database, migrations_dir=migrations_dir)


def test_migration_file_gap_1_3_rejected(tmp_path: Path, migrations_dir: Path) -> None:
    database = tmp_path / "crawler.db"
    write_bootstrap(migrations_dir)
    write_migration(migrations_dir, 3, "third", "SELECT 3;")
    with pytest.raises(MigrationDiscoveryError, match="missing \\[2\\]"):
        migrate(database, migrations_dir=migrations_dir)


def test_applied_history_gap_1_3_rejected_before_pending_executes(
    tmp_path: Path, migrations_dir: Path
) -> None:
    database = tmp_path / "crawler.db"
    write_bootstrap(migrations_dir, "CREATE TABLE t1 (id INTEGER);")
    write_migration(migrations_dir, 2, "second", "CREATE TABLE t2 (id INTEGER);")
    write_migration(migrations_dir, 3, "third", "CREATE TABLE t3 (id INTEGER);")
    migrate(database, migrations_dir=migrations_dir)
    with managed_connection(database) as connection:
        connection.execute("DELETE FROM schema_migrations WHERE version = 2")
    with pytest.raises(MigrationIntegrityError, match="contiguous prefix"):
        migrate(database, migrations_dir=migrations_dir)
    with managed_connection(database) as connection:
        versions = [
            row[0]
            for row in connection.execute(
                "SELECT version FROM schema_migrations ORDER BY version"
            )
        ]
    assert versions == [1, 3]


def test_applied_history_must_be_contiguous_prefix(
    tmp_path: Path, migrations_dir: Path
) -> None:
    database = tmp_path / "crawler.db"
    write_bootstrap(migrations_dir, "CREATE TABLE t1 (id INTEGER);")
    write_migration(migrations_dir, 2, "second", "CREATE TABLE t2 (id INTEGER);")
    write_migration(migrations_dir, 3, "third", "CREATE TABLE t3 (id INTEGER);")
    migrate(database, migrations_dir=migrations_dir)
    with managed_connection(database) as connection:
        connection.execute("DELETE FROM schema_migrations WHERE version IN (1, 2)")
    with pytest.raises(MigrationIntegrityError, match="contiguous prefix"):
        migrate(database, migrations_dir=migrations_dir)


def test_applied_migration_name_mismatch_raises(
    tmp_path: Path, migrations_dir: Path
) -> None:
    database = tmp_path / "crawler.db"
    write_bootstrap(migrations_dir)
    migrate(database, migrations_dir=migrations_dir)
    (migrations_dir / "0001_schema_migrations.sql").rename(
        migrations_dir / "0001_renamed.sql"
    )
    with pytest.raises(MigrationIntegrityError, match="name mismatch"):
        migrate(database, migrations_dir=migrations_dir)

"""Deterministic SQLite migration runner (CRAWL-002).

Migrations are numbered SQL files named ``NNNN_description.sql`` stored under
``bit_crawler/db/sql/``. The runner:

- discovers and parses migration files,
- sorts them by numeric version,
- compares the SHA-256 of already-applied migrations against recorded history,
- applies only unapplied migrations, in numeric order.

Bootstrap path (documented decision, approach B):
    ``0001_schema_migrations.sql`` contains the ``CREATE TABLE
    schema_migrations`` statement. The runner detects a missing tracking table
    as "no migrations applied", applies the numbered migrations from scratch,
    and verifies the tracking table exists immediately after the first
    migration executes. Every successful migration and its history record are
    committed together inside one explicit transaction.

No business tables (``urls``, ``crawl_runs``, ``discoveries``, ``links``) are
created here; those belong to CRAWL-003 and later tickets.
"""

from __future__ import annotations

import hashlib
import re
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from bit_crawler.db.connection import managed_connection

__all__ = [
    "Migration",
    "MigrationDiscoveryError",
    "MigrationError",
    "MigrationIntegrityError",
    "MigrationResult",
    "bundled_migrations_dir",
    "discover_migrations",
    "migrate",
]

SCHEMA_VERSION_TABLE = "schema_migrations"

FILENAME_PATTERN = re.compile(r"^(?P<version>\d{4})_(?P<name>[^.]+)\.sql$")


class MigrationError(Exception):
    """Base error for the migration runner."""


class MigrationDiscoveryError(MigrationError):
    """Migration files are malformed, duplicated, or missing."""


class MigrationIntegrityError(MigrationError):
    """Applied migration history does not match the current migration files."""


@dataclass(frozen=True)
class Migration:
    """A parsed, discovered migration file."""

    version: int
    name: str
    filename: str
    checksum: str
    sql: str


@dataclass(frozen=True)
class AppliedMigration:
    """A schema-migrations history record."""

    version: int
    name: str
    checksum: str
    applied_at: str


@dataclass(frozen=True)
class MigrationResult:
    """Outcome of a ``migrate()`` run."""

    previous_version: int | None
    current_version: int | None
    applied_versions: tuple[int, ...]


def bundled_migrations_dir() -> Path:
    """Return the packaged SQL migrations directory."""
    return Path(__file__).parent / "sql"


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def discover_migrations(migrations_dir: Path) -> list[Migration]:
    """Discover, parse, and validate migration files in a directory.

    Raises :class:`MigrationDiscoveryError` for missing directories, malformed
    filenames, or duplicate versions. Migrations must form one contiguous
    sequence of versions starting at 1; gaps are rejected. Returns migrations
    sorted by version.
    """
    if not migrations_dir.is_dir():
        raise MigrationDiscoveryError(
            f"migrations directory does not exist: {migrations_dir}"
        )

    by_version: dict[int, Migration] = {}
    for candidate in sorted(migrations_dir.iterdir()):
        if not candidate.is_file():
            continue
        if candidate.suffix != ".sql":
            continue
        match = FILENAME_PATTERN.match(candidate.name)
        if match is None:
            raise MigrationDiscoveryError(
                f"malformed migration filename: {candidate.name} "
                "(expected NNNN_description.sql)"
            )
        version = int(match.group("version"))
        if version in by_version:
            raise MigrationDiscoveryError(
                f"duplicate migration version {version:04d}: {candidate.name}"
            )
        text = candidate.read_text(encoding="utf-8")
        by_version[version] = Migration(
            version=version,
            name=match.group("name"),
            filename=candidate.name,
            checksum=_sha256_hex(text),
            sql=text,
        )

    if not by_version:
        raise MigrationDiscoveryError(f"no migration files found in {migrations_dir}")

    versions = sorted(by_version)
    expected = list(range(1, versions[-1] + 1))
    if versions != expected:
        missing = [version for version in expected if version not in by_version]
        raise MigrationDiscoveryError(
            "migration versions must be contiguous starting at 1; "
            f"found {versions}, missing {missing}"
        )

    return [by_version[version] for version in versions]


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    row = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    return row is not None


def _read_applied(connection: sqlite3.Connection) -> dict[int, AppliedMigration]:
    """Read applied history, or return empty when the tracking table is absent."""
    if not _table_exists(connection, SCHEMA_VERSION_TABLE):
        return {}
    rows = connection.execute(
        f"SELECT version, name, checksum, applied_at "
        f"FROM {SCHEMA_VERSION_TABLE} ORDER BY version"
    ).fetchall()
    return {
        int(version): AppliedMigration(
            version=int(version), name=name, checksum=checksum, applied_at=applied_at
        )
        for version, name, checksum, applied_at in rows
    }


def _verify_applied_prefix(
    applied: dict[int, AppliedMigration],
    migrations: list[Migration],
) -> None:
    """Validate recorded history is an exact contiguous prefix.

    Recorded versions must equal ``1..k`` for some ``k`` (k can be 0 when no
    migrations are applied) so a corrupted history can never let a later
    migration apply before an earlier, missing one. Membership of each recorded
    version in the discovered files is checked separately by
    :func:`_verify_applied_history`; both run before any pending migration
    executes.
    """
    discovered_versions = [migration.version for migration in migrations]
    if not discovered_versions:
        raise MigrationDiscoveryError("discovered migration sequence is empty")

    applied_versions = sorted(applied)
    if applied_versions != list(range(1, len(applied_versions) + 1)):
        missing = [
            version
            for version in range(1, max(applied_versions, default=0) + 1)
            if version not in applied
        ]
        raise MigrationIntegrityError(
            "applied migration history must be a contiguous prefix "
            "of the discovered migration sequence; "
            f"recorded versions {applied_versions}, missing {missing}"
        )


def _verify_applied_history(
    applied: dict[int, AppliedMigration],
    migrations: list[Migration],
) -> None:
    """Ensure recorded history matches the current migration files."""
    by_version: dict[int, Migration] = {m.version: m for m in migrations}
    for version in sorted(applied):
        record = applied[version]
        migration = by_version.get(version)
        if migration is None:
            raise MigrationIntegrityError(
                f"applied migration {version:04d} ({record.name}) has no "
                f"matching migration file"
            )
        if migration.name != record.name:
            raise MigrationIntegrityError(
                f"migration name mismatch for already-applied migration "
                f"{version:04d}: recorded {record.name!r} but file provides "
                f"{migration.name!r}. Never rename an applied migration; add "
                f"a new migration instead."
            )
        if migration.checksum != record.checksum:
            raise MigrationIntegrityError(
                f"checksum mismatch for already-applied migration {version:04d} "
                f"({migration.name}). Never edit an applied migration; add a new "
                f"migration instead."
            )


def _apply_one(
    connection: sqlite3.Connection, migration: Migration, *, bootstrap: bool
) -> None:
    """Apply a single migration and record it, atomically."""
    connection.execute("BEGIN")
    try:
        connection.executescript(migration.sql)
        if bootstrap and not _table_exists(connection, SCHEMA_VERSION_TABLE):
            raise MigrationError(
                "bootstrap failure: the first migration "
                f"({migration.filename}) did not create "
                f"`{SCHEMA_VERSION_TABLE}`"
            )
        connection.execute(
            f"INSERT INTO {SCHEMA_VERSION_TABLE} "
            f"(version, name, checksum, applied_at) VALUES (?, ?, ?, ?)",
            (
                migration.version,
                migration.name,
                migration.checksum,
                _utc_now_iso(),
            ),
        )
        connection.execute("COMMIT")
    except Exception:
        connection.execute("ROLLBACK")
        raise


def migrate(database_path: Path, migrations_dir: Path | None = None) -> MigrationResult:
    """Upgrade ``database_path`` to the latest bundled schema version.

    Deterministic and idempotent: a second call applies nothing. Failure of any
    pending migration rolls back that migration's transaction and re-raises as
    :class:`MigrationError`.

    ``migrations_dir`` overrides the bundled migration directory and exists
    only as an internal/testing facility. Production code should use the
    default bundled migrations.
    """
    migrations = discover_migrations(
        migrations_dir if migrations_dir is not None else bundled_migrations_dir()
    )

    with managed_connection(database_path) as connection:
        applied = _read_applied(connection)
        _verify_applied_prefix(applied, migrations)
        _verify_applied_history(applied, migrations)

        bootstrap = not applied
        applied_before = max(applied) if applied else None
        applied_this_run: list[int] = []
        first_applied = True

        for migration in migrations:
            if migration.version in applied:
                continue
            try:
                _apply_one(connection, migration, bootstrap=bootstrap and first_applied)
            except MigrationError:
                raise
            except Exception as exc:
                raise MigrationError(
                    "migration "
                    f"{migration.version:04d} ({migration.name}) failed: {exc}"
                ) from exc
            applied_this_run.append(migration.version)
            first_applied = False

        applied_versions = tuple(sorted(set(applied) | set(applied_this_run)))
        current_version = applied_versions[-1] if applied_versions else None

        return MigrationResult(
            previous_version=applied_before,
            current_version=current_version,
            applied_versions=tuple(applied_this_run),
        )

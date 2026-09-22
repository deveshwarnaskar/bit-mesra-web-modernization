# bit-crawler

Crawler and discovery pipeline for the BIT Mesra public web modernization
prototype (unofficial).

Status: **CRAWL-001 foundation + CRAWL-002 migration runner + CRAWL-003 URL
registry persistence.** The package contains no network code, no crawling
logic, and no crawler business tables (`links`, `snapshots`). It provides
linting, testing, packaging foundations, a deterministic SQLite migration
runner, and the durable crawl/URL-registry data model.

## Database migrations

`bit_crawler.db.migrations.migrate(database_path)` upgrades an SQLite database
to the latest schema version.

### How migrations are named

Migration files live in `src/bit_crawler/db/sql/` and must match:

```text
NNNN_description.sql
```

where `NNNN` is a monotonically increasing numeric version (e.g.
`0001_schema_migrations.sql`). The runner discovers all `*.sql` files, sorts
them by version, verifies the SHA-256 checksum of every already-applied
migration, and applies only the unapplied ones in numeric order. Both fresh
databases and repeated runs are handled deterministically: running `migrate()`
twice applies nothing on the second call.

Versions must form a contiguous sequence starting at `0001`; a first file at
`0002` or a gap between files (e.g. `0001` and `0003` with no `0002`) is
rejected at discovery time with `MigrationDiscoveryError`. The runner owns the
integrity of `schema_migrations`: the recorded versions must be an exact
contiguous prefix of the on-disk sequence, so a later migration can never be
applied when an earlier one is missing. Tampered history is rejected by
`MigrationIntegrityError` before any pending SQL executes.

The first migration (`0001_schema_migrations.sql`) bootstraps the
`schema_migrations` tracking table, which records:
`version`, `name`, `checksum`, `applied_at` (UTC ISO-8601).

**Warning:** never edit or rename an already-applied migration. The runner
rejects any already-applied migration whose file content changes (checksum
mismatch) or whose description changes (name mismatch) by raising
`MigrationIntegrityError`. Add a new numbered migration instead.

### Transaction ownership

The connection is opened with `sqlite3.connect(..., autocommit=True)`, so there
is no implicit SQLite transaction around individual statements. The migration
runner explicitly executes `BEGIN` before each migration, runs the migration
SQL and writes its `schema_migrations` history record, then closes the
transaction with `COMMIT` (or `ROLLBACK` on failure). While that explicit
transaction is active, the migration SQL and its history record are committed
atomically. Keeping transaction control exclusively inside the runner makes
rollback behavior deterministic and testable; embedding
`BEGIN`/`COMMIT`/`ROLLBACK` in a migration would unwind the runner's
transaction boundary and corrupt the history record it writes alongside the
migration. Migration SQL files therefore must NOT contain their own `BEGIN`,
`COMMIT`, or `ROLLBACK` statement.

## URL registry (CRAWL-003)

CRAWL-003 adds durable persistence for the crawler pipeline: `crawl_runs`,
`urls`, and `discoveries`.

- **`crawl_runs`** — one row per crawl run, storing an immutable deterministic
  JSON configuration snapshot and lifecycle status (`created`, `running`,
  `completed`, `failed`, `cancelled`, `review_required`).
- **`urls`** — one row per canonical URL **identity**. `normalized_url` is the
  unique identity key; `raw_url` keeps the first registered spelling. The URL
  registry does not normalize URLs — CRAWL-004 handles normalization.
- **`discoveries`** — one row per observation event; provenance is
  many-to-one. A single normalized URL may have many discovery records (from
  the official sitemap, recon exports, manual seeds, internal links, redirects,
  or reviews) with different raw spellings, parent pages, and crawl runs. The
  exact spelling of each observation is preserved in `discovered_raw_url`; it
  is never overwritten.

Access goes through `bit_crawler.registry.RegistryRepository`, typed with
immutable dataclass records (`CrawlRun`, `UrlRecord`, `DiscoveryRecord`) and
explicit errors (`RegistryError`, `RegistryValidationError`,
`RegistryNotFoundError`). No live crawling exists yet.

## Requirements

- Python 3.12 or newer

## Local setup

From this directory (`services/crawler`):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

## Lint

```bash
ruff check .
```

## Format check (optional)

```bash
ruff format --check .
```

## Tests

```bash
pytest
```

## Notes

- No runtime dependencies are declared yet. `httpx`, `beautifulsoup4`,
  `lxml`, and `pydantic` will be added by the tickets that require them.
- No network calls are made or permitted.
- The registry tables (`crawl_runs`, `urls`, `discoveries`) exist; crawler
  business tables (`links`, `snapshots`) belong to CRAWL-012 and later.
- No URL normalization, sitemap parsing, HTTP fetching, or link extraction
  exists yet; those belong to CRAWL-004+.
- Test discovery is configured in `pyproject.toml` (`testpaths`, `pythonpath`)
  and works without IDE-specific setup.
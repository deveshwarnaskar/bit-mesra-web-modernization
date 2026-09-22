# bit-crawler

Crawler and discovery pipeline for the BIT Mesra public web modernization
prototype (unofficial).

Status: **CRAWL-001 foundation + CRAWL-002 migration runner.** The package
contains no network code, no crawling logic, and no crawler business tables
yet. It provides linting, testing, packaging foundations and a deterministic
SQLite migration runner.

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

The first migration (`0001_schema_migrations.sql`) bootstraps the
`schema_migrations` tracking table, which records:
`version`, `name`, `checksum`, `applied_at` (UTC ISO-8601).

**Warning:** never edit an already-applied migration. The runner rejects any
already-applied migration whose file content changes (checksum mismatch) by
raising `MigrationIntegrityError`. Add a new numbered migration instead.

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
- No crawler business tables (`urls`, `crawl_runs`, `discoveries`, `links`)
  exist yet; those belong to CRAWL-003 and later.
- Test discovery is configured in `pyproject.toml` (`testpaths`, `pythonpath`)
  and works without IDE-specific setup.
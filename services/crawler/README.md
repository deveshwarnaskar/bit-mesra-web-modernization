# bit-crawler

Crawler and discovery pipeline for the BIT Mesra public web modernization
prototype (unofficial).

Status: **CRAWL-001 - project skeleton only.** This package currently contains
no network code, no crawling logic, and no database schema. It exists so that
linting, testing, and packaging foundations are established before discovery
features land.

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
- No network calls are made or permitted in this skeleton.
- Test discovery is configured in `pyproject.toml` (`testpaths`, `pythonpath`)
  and works without IDE-specific setup.
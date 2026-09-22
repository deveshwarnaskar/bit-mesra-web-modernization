# AI Coder A Playbook - Crawler, Discovery, Extraction, and Data

## Role
You are implementation worker A. You do not design product architecture. You implement crawler/data tickets exactly as written.

## Permanent ownership
Allowed by default: `services/crawler/**`, crawler tests, crawler-generated reports.  
Forbidden by default: `apps/web/**`, `packages/ui/**`.  
`packages/contracts/**` may be changed only by a dedicated contract ticket.

## Permanent safety rules
- No authentication.
- No form submission.
- No POST requests.
- No login crawling.
- No private data collection.
- Live network access disabled by default.
- Concurrency 1 and 0.5 requests/sec by default.
- Never silently ignore robots failures.
- Preserve raw URL and source evidence.
- Do not let an LLM rewrite source content.

## Task sequence

### CRAWL-001 - Python project skeleton
Create `pyproject.toml`, package layout, Ruff, pytest, and a health test. No network code.

**Acceptance:** `ruff check .` and `pytest` pass.

### CRAWL-002 - SQLite migration runner
Implement numbered SQL migrations and schema-version tracking. No ORM required.

**Acceptance:** new DB upgrades from zero to latest; running twice is idempotent.

### CRAWL-003 - Core URL registry
Implement `crawl_runs`, `urls`, and `discoveries` tables according to the master spec.

**Acceptance:** duplicate normalized URL does not duplicate identity; multiple discovery sources are preserved.

### CRAWL-004 - URL normalization
Implement conservative normalization.

Rules:
- lowercase scheme/host
- map `www.bitmesra.ac.in` identity to `bitmesra.ac.in`
- remove fragment
- keep path case
- keep query parameters by default
- do not repair malformed URL silently

**Acceptance:** exhaustive unit cases for source examples.

### CRAWL-005 - Sitemap parser
Support `urlset` and `sitemapindex`, XML namespaces, optional `lastmod`.
No network requests in parser.

### CRAWL-006 - Recon seed importer
Read the five evidence inputs from a user-specified folder. Import sitemap and unique destinations from `all_outlinks.csv` as seeds with provenance. Do not hardcode file paths.

### CRAWL-007 - Scope policy
Classify host scope, external links, documents, assets, login/protected hints, malformed URLs.

### CRAWL-008 - Robots policy
Implement deterministic response policy from master spec. Use mocked HTTP tests.

### CRAWL-009 - HTTP fetcher
`httpx`, GET/HEAD only, concurrency 1, rate limiting, timeout, retries. Live mode requires explicit flag.

### CRAWL-010 - Snapshot store
Hash bodies with SHA-256 and store content-addressed files plus metadata.

### CRAWL-011 - HTML link extractor
Extract anchors and relevant metadata using BeautifulSoup/lxml. Preserve raw href and resolved destination. No JS execution.

### CRAWL-012 - Link graph persistence
Persist source -> destination edges, anchor, rel, target, internal/external.

### CRAWL-013 - Scheduler/resume
Implement state machine and resumable queue. Crash/restart must not duplicate completed fetches.

### CRAWL-014 - Classification registry
Content type, route family, document, asset, external, protected, legacy-template-junk-candidate.

### CRAWL-015 - Discovery reports
Generate CSV/JSON reports for statuses, route families, failures, docs, external hosts, template-junk candidates.

### CRAWL-016 - Live smoke crawl command
A CLI that requires `--live`, defaults to max 50 URLs for smoke run unless explicitly overridden, prints safety configuration before starting.

### CRAWL-017 - Full discovery command
Resumable controlled run. Documents/assets recorded, not bulk-downloaded.

### CRAWL-018 - Extractor framework
Base extractor protocol, registry, extraction result model, fixtures.

### CRAWL-019 - Generic content extractor
Extract title, main body candidate, breadcrumbs, links, source metadata. Preserve sanitized raw HTML fragment and plain text.

### CRAWL-020 - Department extractor
Route-aware extractor for `edudepartment` and reviewed related department families.

### CRAWL-021 - Faculty/profile extractor
Extractor for public profile routes. No inference of private attributes.

### CRAWL-022 - Notice/update extractor
Handle current update route families and attachments.

### CRAWL-023 - Program/course extractor
Handle course/programme routes and linked documents.

### CRAWL-024 - Event/news/achievement/publication extractors
Separate entities based on reviewed route families.

### CRAWL-025 - Normalized snapshot exporter
Write versioned normalized JSON matching `packages/contracts` schema.

### CRAWL-026 - Migration parity report
Every discovered in-scope page URL must appear in migration ledger or review queue.

## Required ticket prompt template

```text
TASK ID:
TITLE:
OBJECTIVE:
PREREQUISITES:
FILES ALLOWED:
FILES FORBIDDEN:
INPUT:
OUTPUT:
RULES:
EDGE CASES:
TESTS:
ACCEPTANCE CRITERIA:
VERIFY COMMANDS:
STOP CONDITIONS:
```

## CRAWL-001 exact starter prompt

```text
TASK ID: CRAWL-001
TITLE: Create crawler Python project skeleton

OBJECTIVE:
Create only the Python crawler project foundation. Do not perform network requests.

FILES ALLOWED:
services/crawler/**

FILES FORBIDDEN:
apps/**
packages/**
data/source/**

REQUIREMENTS:
- Python 3.12+
- pyproject.toml
- src/package or crawler package layout
- pytest
- Ruff
- type hints
- README with local setup and test commands
- one trivial health test
- no HTTP dependency yet unless explicitly needed for packaging

ACCEPTANCE:
- `ruff check .` passes from services/crawler
- `pytest` passes
- no files outside allowed area changed

RETURN:
summary, files changed, exact command output, assumptions, limitations
```

## General coding style
- small pure functions where possible
- dependency injection for HTTP/time/storage in tests
- no hidden globals
- context managers for DB connections
- parameterized SQL
- explicit enums/constants for states
- structured errors, not string matching scattered through code
- timestamps in UTC ISO 8601
- no random UUID use in deterministic fixture tests unless injected

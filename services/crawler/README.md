# bit-crawler

Crawler and discovery pipeline for the BIT Mesra public web modernization
prototype (unofficial).

Status: **CRAWL-001 through CRAWL-025 complete.**
Live network access remains strictly disabled by default; controlled HTTP transport
exists from CRAWL-009 and controlled live smoke crawl exists from CRAWL-016 (requiring
explicit `--live` flag). Extractor framework (CRAWL-018) is fully offline and deterministic.
Department extractor (CRAWL-020) provides deterministic offline extraction for academic
department landing pages. Profile extractor (CRAWL-021) provides deterministic offline
extraction for reviewed public faculty and staff profiles. Notice batch extractor (CRAWL-022)
provides deterministic offline batch extraction of current-updates listing pages into normalized
Notice entities. Program extractor (CRAWL-023) provides deterministic offline extraction for individual
public course/programme detail pages into normalized Program entities. Normalized snapshot exporter
(CRAWL-025) provides deterministic offline export of frozen Gate-3 HTML snapshots into v2 public-content dataset.
The package provides linting, testing, packaging foundations, a deterministic
SQLite migration runner, the durable crawl/URL-registry data model, the canonical HTTP(S) URL
identity function future discovery tickets call before registering a URL, an offline sitemap
parser that turns caller-supplied XML into immutable typed records, and an offline importer that
seeds the registry from a caller-supplied reconnaissance evidence folder.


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

## URL normalization (CRAWL-004)

`bit_crawler.normalization.normalize_url(raw_url)` derives a canonical HTTP(S)
identity without ever mutating the caller's raw spelling.

- **Plain transformations only** — lowercase scheme and hostname, map the
  documented `www.bitmesra.ac.in` alias to `bitmesra.ac.in`, strip the URL
  fragment, and remove default ports (`http:80`, `https:443`).
- **Source spelling is preserved** — `raw_url` on the result always equals the
  exact caller input; it is immutable evidence.
- **Identity-only** — normalization never decides whether a host is internal,
  external, protected, or crawlable; host scope is a later ticket.
- **No silent repairs** — paths keep their case, repeated slashes, dot
  segments, trailing slash, query ordering, duplicate keys, blank values, and
  parameter case. Percent-encoding is only uppercased inside valid triplets and
  never decoded; an explicit empty query delimiter (`.../path?`) and an
  explicit empty port delimiter (`https://host:/path`) are kept.
- **Malformed URLs require review** — empty/whitespace input, outer whitespace,
  missing scheme/hostname, relative URLs, unsupported schemes, userinfo,
  invalid ports, unparseable authorities (e.g. unclosed IPv6 brackets), invalid
  percent escapes, control characters, literal interior spaces, and suspicious
  concatenated absolute URLs produce `review_required=True` with deterministic
  machine-readable warnings instead of a guessed identity. Control characters
  always take precedence over whitespace repair, and interior spaces are never
  silently percent-encoded. A mechanically obvious repair (such as stripping
  outer whitespace) appears only in `suggested_repair` and is never
  substituted for the raw URL.

No network crawling exists yet; callers normalize first, then register the
result with `RegistryRepository.register_url(raw_url, normalized_url)`.

## Sitemap parser (CRAWL-005)

`bit_crawler.sitemap.parse_sitemap(content)` parses caller-supplied sitemap XML
(str or bytes) into an immutable `SitemapParseResult` without any network I/O.

- **Root support** — ordinary `urlset` documents and `sitemapindex` documents
  are recognized by local element name, so a namespace prefix is never
  required. `sitemapindex` entries are recorded as child sitemap references
  only; fetching or recursively parsing child sitemaps is out of scope here.
- **Evidence preserved verbatim** — each record keeps `raw_loc` and
  `raw_lastmod` exactly as found, in source order (`record_index`), and
  duplicates are never deduplicated inside the parser.
- **Derived normalization only** — the CRAWL-004 `normalize_url` result for
  `raw_loc` is attached as `normalization`; it never replaces the raw value.
- **Review-required rather than discard** — missing/blank `loc`, malformed
  concatenated URLs, and malformed `lastmod` values stay visible with
  machine-readable warnings (`missing_loc`, `blank_loc`,
  `invalid_lastmod`, `embedded_absolute_url`, ...) instead of being dropped.
  `lastmod` accepts only the sitemap W3C datetime profile (`YYYY-MM-DD`, or
  `YYYY-MM-DDTHH:MM:SS` with `Z`/numeric offset and optional fractional
  seconds); permissive ISO forms such as `20260922`, `2026-W39-2`, or a
  timestamp without seconds/timezone are rejected as `invalid_lastmod`.
- **Security** — the parser rejects any document containing a `<!DOCTYPE>`
  declaration, uses only the standard library `xml.etree`, so no external
  entity, DTD, or schema is ever resolved or fetched, and invalid UTF-8 byte
  input is reported as a deterministic `invalid_utf8` document warning rather
  than an uncaught exception.

No network crawling exists yet; the parser is the offline first stage of the
discovery pipeline (CRAWL-006+).

## Recon seed importer (CRAWL-006)

`bit_crawler.recon.import_recon_seeds(evidence_dir, repository, *,
observed_at=...)` reads a **caller-supplied evidence directory** and imports
initial discovery seeds into the CRAWL-003 URL registry, fully offline.

- **Caller-supplied folder** — the evidence path is an argument; it is never
  hard-coded. The directory must contain exactly five files: `sitemap.xml`,
  `list_mode_export.csv`, `internal_all.csv`, `external_all.csv`, and
  `all_outlinks.csv`. Missing files fail with `ReconEvidenceMissingError`;
  malformed CSV structure fails with `ReconEvidenceFormatError`;
  `ReconImportError` is the base error type.
- **Seeds come from two files** — `sitemap.xml` and `all_outlinks.csv` create
  seeds. The other three files are validated as present/readable but are not
  parsed by this ticket and no parsing behavior is invented for them.
- **Sitemap import** — `sitemap.xml` is read as bytes and passed through
  `parse_sitemap`. `urlset` records and `sitemapindex` children are registered
  as discovered identities with `official_sitemap` provenance; child sitemaps
  are never fetched or recursively parsed. A malformed `lastmod` alone does not
  block a valid loc from becoming a seed, and no `lastmod` is ever rewritten.
- **Outlink import** — `all_outlinks.csv` is read BOM-safe (`utf-8-sig`) with
  `csv.DictReader`. Rows are deduplicated to one seed per **exact raw
  Destination** string using the first occurrence (the header row is line 1, so
  data `source_ref` values read `all_outlinks.csv:row:2`, `:3`, ...). Raw
  destinations are preserved verbatim before `normalize_url` is applied; the
  `Source` column is evidence context only (the link graph is CRAWL-012).
- **No networking** — the importer performs zero network requests and adds no
  runtime dependencies.
- **Malformed URLs become review issues** — any loc/destination whose
  normalization is `review_required` or lacks a `normalized_url` is never
  guessed or registered; it produces a `ReconImportIssue` with the exact raw
  URL, deterministic warnings, and (when present) a repair suggestion in
  `suggested_repair` that is never auto-applied. Raw evidence files are never
  modified.
- **Scope and classification deferred** — seeds are registered as
  `UrlClassification.UNKNOWN` with `CrawlState.PENDING`; page/document/asset/
  external/protected/junk classification belongs to CRAWL-007/CRAWL-014.
- **Determinism and idempotency** — `observed_at` must be timezone-aware and
  drives every `seen_at`/`discovered_at`; system local time is never used. The
  same evidence, `observed_at`, and `crawl_run_id` re-run creates no duplicate
  discovery events.

The importer returns an immutable `ReconImportResult` with counts for sitemap
records, outlink rows/destinations, unique normalized identities touched, and
review issues. It uses only the existing sitemap parser, URL normalizer, and
`RegistryRepository.register_url` / `record_discovery`; no migrations are added.

## Scope policy (CRAWL-007)

`bit_crawler.scope.evaluate_scope(raw_url, *, normalization_result=None)`
evaluates a URL against crawl boundary rules deterministically and offline,
returning an immutable `ScopeDecision` with host scope, classification,
prescribed crawl action, and machine-readable reasons.

- **Precedence order** — Classification strictly enforces safety precedence:
  malformed input → host scope → protected-service detection → document
  detection → asset detection → public page fallback.
- **Safety precedence** — Protected-service evidence strictly supersedes
  file-extension matching. For example, `/login/manual.pdf`, `/erp/app.js`, and
  `/webmail/help.css` classify as `PROTECTED_SERVICE` + `REGISTER_ONLY`, never
  as `DOCUMENT` or `ASSET`.
- **Boundary-aware token matching** — Protected terms (`login`, `signin`,
  `sign-in`, `auth`, `oauth`, `authentication`, `account`, `password`,
  `webmail`, `erp`) match discrete path segments, delimited tokens, and query
  parameter keys/values across a single-pass percent-decoded safety inspection
  view without mutating raw or canonical URL identity. Words containing
  protected substrings like `/accounting`, `/author`, `/oauthresearch`,
  `/students`, `/fees`, `/admissions`, and `/placement` are not falsely flagged.
- **Host scope rules** — The exact allowed host is `bitmesra.ac.in` (and the
  canonicalized `www.bitmesra.ac.in` alias). Subdomains (`*.bitmesra.ac.in`) map
  to `DISALLOWED_SUBDOMAIN` + `REGISTER_ONLY` (`PROTECTED_SERVICE` if protected
  tokens exist, otherwise `OTHER`). External hosts map to `EXTERNAL` +
  `REGISTER_ONLY` (`EXTERNAL_SERVICE` for recognized service hosts, otherwise
  `EXTERNAL_REFERENCE`).
- **Documents & assets** — Case-insensitive document extensions (`.pdf`, `.doc`,
  `.docx`, `.xls`, `.xlsx`, `.ppt`, `.pptx`) map to `DOCUMENT` + `REGISTER_ONLY`.
  Images and scripts map to `ASSET` + `REGISTER_ONLY`. Styles and fonts map to
  `ASSET` + `IGNORE_CONTENT`.
- **Normalization consistency** — When a `normalization_result` is passed, its
  `raw_url` must match the caller's `raw_url` exactly or `ValueError` is raised.
- **Pure and offline** — Zero network access and zero database interactions.

## Robots policy (CRAWL-008)

`bit_crawler.robots.evaluate_robots_response(status_code, body=None, *, retry_after=None)`
and `bit_crawler.robots.evaluate_robots_failure(reason=...)` interpret observed
robots HTTP response outcomes and network failures deterministically, returning
an immutable `RobotsDecision`.

- **Master spec status mapping** —
  - `HTTP 200` -> `PARSE_AND_OBEY` (`AVAILABLE`): Parses supplied body and obeys rules.
  - `HTTP 404 / 410` -> `CONTINUE_PUBLIC_ONLY` (`MISSING`): Records missing robots; crawler continues under public-only scope policy.
  - `HTTP 401 / 403` -> `STOP_HOST_REVIEW` (`ACCESS_DENIED`): Halts crawling on host; flags review required.
  - `HTTP 429` -> `BACK_OFF` (`RATE_LIMITED`): Preserves caller-supplied `Retry-After` without inventing arbitrary delays.
  - `HTTP 500-599` -> `STOP_HOST_REVIEW` (`SERVER_ERROR`): Halts host crawl; requires human review.
  - Unexpected statuses / redirects -> `REVIEW` (`UNEXPECTED_STATUS`).
- **Terminal network failure** — `evaluate_robots_failure()` returns `REVIEW` (`NETWORK_FAILURE`).
- **Core safety invariant** — A robots failure NEVER grants unrestricted crawling permission. `is_path_allowed()` returns `False` for any failed robots evaluation.
- **Crawler user-agent** — Uses default project-neutral identifier `bit-mesra-modernization-crawler` (`DEFAULT_USER_AGENT`), never impersonating external search engines or browsers. Exact user-agent group matching takes precedence over wildcard `*`.
- **Parser and matching scope** — Implements the deterministic robots matching subset required by CRAWL-008, including case-sensitive path matching, longest-match precedence, and Allow-over-Disallow tie handling without live network access. Supports `User-agent`, `Disallow`, `Allow`, `Sitemap`, comments, CRLF/LF line endings, and surfaces syntax errors. An empty `Disallow:` directive contributes no restriction of its own and does NOT erase previously declared Disallow rules in the same group.
- **Pure and offline** — Zero network calls and zero database operations.

## HTTP transport (CRAWL-009)

`bit_crawler.http.SafeFetcher` provides a controlled, safe HTTP transport for the crawler.

- **Networking OFF by default** — `live_network_enabled=False` by default. Any attempt to send a request fails before transport invocation with `LiveNetworkDisabledError`. Explicit caller configuration is required; no environment variables may silently enable networking.
- **Safety envelope cannot be weakened** — `FetchConfig` strictly enforces that configuration cannot broaden or weaken safety limits. `allowed_host` must be `bitmesra.ac.in`, `follow_subdomains` must be `False`, `requests_per_second` must be `0 < rps <= 0.5`, `timeout_seconds` must be `0 < timeout <= 20.0`, `max_retries` must be `0 <= retries <= 2`, and `user_agent` must match `DEFAULT_USER_AGENT`. Violations fail immediately upon configuration.
- **Safe transport error reporting** — `TransportFailureError` strictly stores structured attributes (`attempts`, `reason`) and a sanitized message (`HTTP transport failed after N attempts: <Reason>`). It never echoes target URLs, query strings, headers, cookies, or credentials into public error messages.
- **Ordinary fetch requires dual gates** — Every content fetch via `fetch()` must pass both CRAWL-007 scope policy (`HostScope.ALLOWED`, `UrlClassification.PAGE`, `ScopeAction.FETCH_CANDIDATE`) and caller-supplied CRAWL-008 `RobotsDecision` (`is_path_allowed()` must return `True`). Documents, assets, external hosts, subdomains, protected services, and robots disallow/review states are blocked before transport.
- **Robots bootstrap exception** — `fetch_robots(url)` provides a narrow bootstrap path strictly restricted to the exact allowed host (`bitmesra.ac.in`) and the exact path `/robots.txt`. It cannot be reused to fetch ordinary pages.
- **Method policy** — `GET` and `HEAD` only. Other methods (`POST`, `PUT`, `DELETE`, etc.) raise `MethodNotAllowedError`. No form submission.
- **No authentication / credentials** — The fetcher never accepts or generates credentials (`auth=None`, `trust_env=False`, no `Authorization` or `Proxy-Authorization` headers). Callers cannot pass custom headers.
- **Cookies disabled** — No persistent cookie jar is maintained across requests. `Set-Cookie` responses are never sent on subsequent requests.
- **Redirects disabled** — `follow_redirects=False`. 3xx responses are returned directly with `Location` visible for subsequent scope and robots evaluation. External redirect targets are never automatically contacted.
- **Concurrency & rate limiting** — Concurrency is serialized to 1 per fetcher instance (`threading.Lock`). Rate limiting enforces at least 2.0s spacing between outbound request starts (0.5 req/s default), including between retry attempts.
- **Timeouts & retries** — Explicit timeout (default 20s). At most 2 retries (maximum 3 attempts total) strictly for transient transport failures. HTTP status responses (`429`, `401`, `403`, `5xx`) are never retried automatically and return immediately.
- **No live unit tests** — All tests use `httpx.MockTransport` and deterministic clock injection; zero real network requests are made.
- **No persistence or crawl command** — This ticket builds the reusable transport layer only; snapshot persistence is CRAWL-010 and the live smoke CLI is CRAWL-016. The crawler is NOT ready for unrestricted live crawling.

## Snapshot storage (CRAWL-010)

`bit_crawler.snapshots.SnapshotStore` provides deterministic, immutable,
content-addressed filesystem storage for raw HTML response bodies produced
by `FetchResult`.

- **Authoritative storage layout** --
  ```text
  <storage-root>/<run-id>/
  +-- html/
  |   +-- aa/<sha256>.html
  +-- metadata/
  |   +-- aa/<sha256>.json
  +-- manifests/
      +-- urls.jsonl
  ```
- **Content addressing & sharding** -- Response bodies are hashed with SHA-256
  over exact raw bytes and sharded into subdirectories by the first two
  hexadecimal characters (`aa = sha256[:2]`). Raw URLs are never used as
  filenames. Caller-supplied snapshot hashes require canonical 64-character
  lowercase hex SHA-256 (`^[0-9a-f]{64}$`); non-canonical, path-traversal,
  or uppercase hashes are strictly rejected.
- **Exact byte preservation** -- Stored HTML bytes match `FetchResult.body`
  byte-for-byte without re-encoding, HTML normalization, or line ending conversions.
- **Immutable objects & deduplication** -- Body files and content metadata sidecars
  are immutable. Duplicate responses with identical SHA-256 hashes are deduplicated
  and never overwritten. If an existing file on disk has mismatched content,
  `SnapshotIntegrityError` is raised.
- **Content metadata sidecar** -- Stored at `metadata/<shard>/<sha256>.json`, capturing
  intrinsic object properties (`sha256`, `byteLength`, `mediaType`) in canonical
  sorted JSON with EOF newline without URL-specific observation provenance.
  Existing metadata is verified byte-for-byte against exact canonical
  serialization; whitespace differences, key reordering, or missing EOF
  newlines raise `SnapshotIntegrityError`.
- **Append-only URL provenance manifest** -- Appends one canonical JSON object per
  successful observation to `manifests/urls.jsonl` recording `runId`,
  `requestedUrl`, `normalizedUrl`, `responseUrl`, `fetchedAt`, `sha256`,
  `storagePath`, `statusCode`, `contentType`, and `attemptCount`. Writes are
  serialized to prevent corruption. Two URLs with identical bodies share body and
  metadata files while maintaining distinct manifest provenance observations.
- **Caller-supplied timestamp** -- `fetched_at` requires a timezone-aware `datetime`
  canonicalized deterministically to UTC ISO-8601 (`YYYY-MM-DDTHH:MM:SS[.fraction]Z`).
  Naive datetimes are rejected; `datetime.now()` is never called internally.
- **Run ID path safety** -- `run_id` is restricted to conservative tokens
  (`[A-Za-z0-9][A-Za-z0-9._-]{0,127}`), strictly forbidding empty strings, `.`,
  `..`, separators, absolute paths, and storage root escaping.
- **Supported evidence scope** -- Handles GET requests with non-empty bodies and
  HTML media types (`text/html`, `application/xhtml+xml`). Binary documents (PDFs),
  images, CSS, JS, HEAD responses, and missing Content-Type headers raise
  `UnsupportedSnapshotError`.
- **Pure filesystem operations** -- Zero network access and zero database persistence.
  Does not create or modify SQL tables or migrations.
- **Tests** -- All tests use `tmp_path` only; no artifacts are written to project
  `data/`. HTML link extraction and discovery scheduling belong to later tickets.

## HTML link extraction (CRAWL-011)

`bit_crawler.links.extract_links(html, *, source_url)` extracts anchor links from
HTML markup deterministically, purely offline, and in exact document order.

- **Offline and pure** — Zero network access, zero database persistence, and zero
  JavaScript execution. Operates strictly on caller-supplied HTML (`bytes` or `str`)
  and an absolute HTTP/HTTPS `source_url`.
- **Source URL validation** — Requires scheme in (`http`, `https`) and a non-empty
  network location (host). Unsupported schemes, relative URLs, missing hosts, or
  empty values raise `InvalidSourceUrlError`.
- **Target discovery** — Extracts all `<a>` tags with an `href` attribute. Anchors
  lacking an `href` attribute (destinationless anchors) and non-anchor link tags
  (`<link>`, `<area>`, etc.) are ignored.
- **Evidence preservation (`raw_href`)** — The parsed `href` attribute value is
  preserved on `ExtractedLink.raw_href` without CRAWL-004 URL normalization,
  percent-decoding, case folding, fragment removal, or query removal. Parser-level
  HTML decoding may already have occurred; original lexical quote syntax is not claimed
  to be preserved.
- **Effective base resolution** — Relative destinations are resolved against the
  document's effective base URL via standard `urllib.parse.urljoin`. If the document
  contains a `<base href="...">` tag, the first occurrence with a non-empty `href`
  defines the effective base (resolved against `source_url`). Subsequent `<base>`
  tags are ignored per HTML specification.
- **Normalized anchor text** — Anchor text is extracted from all descendant text nodes,
  with whitespace (spaces, tabs, newlines, CRLF) collapsed to single spaces and
  outer whitespace trimmed (`" ".join(text.split())`). Tags with no text yield an empty string.
- **Link metadata** —
  - `rel`: parsed whitespace-separated tokens preserved in order and spelling in a
    `tuple[str, ...]`, empty tuple if absent or blank.
  - `target`: raw target attribute string if present, `None` if omitted.
- **Document order and duplicates** — Extracted links are returned in exact top-to-bottom
  source order as an immutable `tuple[ExtractedLink, ...]`. Duplicate links pointing to
  the same destination are preserved verbatim; deduplication is deferred to later graph
  and scheduling tickets.
- **Robust parsing** — Uses `beautifulsoup4` with the `lxml` parser to handle arbitrary
  real-world web markup, broken tags, unclosed elements, and varied encodings gracefully.

## Link graph persistence (CRAWL-012)

`bit_crawler.link_graph.LinkGraphRepository` persists CRAWL-011 anchor observations
into the SQLite `links` table while preserving source evidence.

- Caller-owned SQLite connections only; the repository never owns or closes them.
- `destination_raw` stores the parsed `raw_href` exactly as supplied by CRAWL-011 or caller input.
- `rel` tokens use compact deterministic JSON array text and preserve token order and spelling.
- Duplicate anchor observations remain separate rows; persistence does not deduplicate them.
- `destination_url_id` is optional and refers only to an already-registered URL identity.
- `is_internal` is explicit caller input at this layer; CRAWL-012 does not classify scope.
- Discovery timestamps are canonical UTC and require timezone-aware caller datetimes.
- No networking, URL registration, scheduling, classification, or fetching occurs here.

## Crawler scheduler (CRAWL-013)

`bit_crawler.scheduler.CrawlScheduler` implements the deterministic SQLite-backed
URL state machine, atomic queue claiming, and crash recovery.

- **Caller-owned SQLite connections only** — The scheduler accepts an existing `sqlite3.Connection`
  and never owns or closes caller connections.
- **Strict state transitions** — Centralized transition table enforces allowed lifecycle progressions:
  - `PENDING -> QUEUED`
  - `FAILED_RETRYABLE -> QUEUED`
  - `QUEUED -> FETCHING`
  - `FETCHING -> FETCHED` (clears errors, records canonical UTC timestamp)
  - `FETCHING -> FAILED_RETRYABLE` (preserves or updates error code/detail)
  - `FETCHING -> FAILED_TERMINAL`
  - `FETCHING -> REVIEW_REQUIRED`
  - `FETCHING -> EXCLUDED`
  - Illegal transitions fail loudly with `InvalidStateTransitionError` without modifying persisted state.
- **Permanent completion** — `FETCHED`, `FAILED_TERMINAL`, `REVIEW_REQUIRED`, and `EXCLUDED` URLs
  are permanent terminal/review states that cannot be requeued or transitioned.
- **Queue ordering & batching** — `queue_ready(limit=...)` transitions eligible `PENDING` and
  `FAILED_RETRYABLE` URLs to `QUEUED` in ascending `urls.id` order. If no eligible URLs exist,
  it cleanly returns an empty tuple.
- **Atomic claim** — `claim_next()` claims the lowest-id `QUEUED` URL, atomically transitions it
  to `FETCHING`, and increments `urls.fetch_count` by 1. Returns `None` if the queue is empty.
- **Crash recovery** — `recover_interrupted()` detects URLs left in `FETCHING` after an unexpected
  process interruption and transitions them to `FAILED_RETRYABLE` without modifying `fetch_count`.
  `FETCHED` URLs are never touched. Repeated recovery calls are idempotent.
- **Pure state management** — Zero network requests, zero URL classification, zero content extraction,
  and zero snapshot writing. Classification belongs to CRAWL-014.

## URL classification registry (CRAWL-014)

`bit_crawler.classification.classify_url(raw_url, *, normalization_result=None)`
provides pure, deterministic, offline classification enrichment.

- **Scope reuse & security precedence** — Reuses existing CRAWL-007 `evaluate_scope()`
  for the initial coarse scope decision. Template junk matching never overrides
  `MALFORMED`, `PROTECTED_SERVICE`, `EXTERNAL_SERVICE`, `EXTERNAL_REFERENCE`,
  `DOCUMENT`, or `ASSET` classifications.
- **Evidence-based template junk registry** — Maintains the exact 19 candidate
  filenames identified in `MASTER_SPEC` 11.9 (`TEMPLATE_JUNK_FILENAMES`).
  Matched URLs receive `UrlClassification.LEGACY_TEMPLATE_JUNK_CANDIDATE` and
  `is_template_junk_candidate=True`.
- **Quarantine candidate, not deletion** — Template junk classification signifies
  a quarantine candidate for later evaluation, never automatic deletion or erasure
  of source discovery evidence.
- **Case-sensitive route family preservation** — Extracts the first non-empty decoded
  path segment (`route_family`) while strictly preserving source casing (`"show"` vs
  `"Show"`, `"content"` vs `"Content"`). Checks membership against the 25 known route
  families from `MASTER_SPEC` 11.10 (`KNOWN_ROUTE_FAMILIES`).
- **Unknown family preservation** — Unknown internal route families are preserved
  verbatim rather than coerced (`known_route_family=False`). Root paths (`"/"`)
  evaluate to `route_family=None`.
- **Content type hints** — Pure URL-evidence-based hint (`"document"`, `"image"`,
  `"style_or_font"`, `"script"`, `"page"`), distinct from server HTTP response headers.
- **Architectural isolation** — Pure functional evaluation with zero live network access,
  zero database mutations, no scheduler dependencies, and no migration disposition logic.
  Reporting is implemented in CRAWL-015.

## Discovery reports (CRAWL-015)

`bit_crawler.reports.DiscoveryReportGenerator(connection)` generates human-reviewable
CSV and JSON evidence projections directly from the SQLite URL registry.

- **Exact seven report files**:
  - `summary.json` — deterministic integer metrics (totals, crawl states, classifications, route families, failures, documents, external hosts, template junk candidates).
  - `statuses.csv` — count per `CrawlState` in stable enum order (including zero counts).
  - `route_families.csv` — count per route family for internal page candidates, preserving case sensitivity and unknown route family flags.
  - `failures.csv` — troubleshooting evidence for URLs in failure/review states, non-null error codes, or HTTP status >= 400, ordered ascending by `url_id`.
  - `documents.csv` — all URLs classified as `DOCUMENT`, ordered ascending by `url_id`. Documents are never fetched or downloaded.
  - `external_hosts.csv` — count per external hostname and classification (`external_reference` vs `external_service`). External hosts are never fetched.
  - `template_junk_candidates.csv` — all URLs classified as `LEGACY_TEMPLATE_JUNK_CANDIDATE` with JSON reasons array, ordered ascending by `url_id`.
- **Classification truth** — Always derives classification from CRAWL-014 `classify_url()`, never relying on stale or `unknown` persisted column values.
- **Quarantine candidate, not deletion** — Template junk items represent review candidates; evidence is preserved intact.
- **Strictly read-only & byte-deterministic** — Executes only SELECT queries; never mutates tables or closes the caller's connection. Outputs are sorted and formatted identically across runs without timestamps or random identifiers.
- **Explicit writer API** — `generator.write_reports(output_dir)` creates `output_dir` if absent, overwrites report files deterministically, preserves unrelated pre-existing files, and rejects file paths.

## Controlled live smoke crawl CLI (CRAWL-016)

`bit-crawler smoke` provides a bounded, safe command-line interface for
executing a controlled live smoke crawl against `bitmesra.ac.in`.

> [!WARNING]
> **LIVE NETWORK REQUESTS**: The smoke command makes real outbound network
> requests **ONLY** when the `--live` flag is explicitly provided. Without `--live`,
> the CLI prints the effective safety configuration and terminates nonzero immediately
> without sending any network traffic. No environment variable can enable live networking.

### Invocation example

```bash
bit-crawler smoke \
  --live \
  --db data/crawler.db \
  --storage-root data/snapshots \
  --run-id smoke-001 \
  --seed https://bitmesra.ac.in/ \
  --max-urls 50 \
  --reports-dir data/reports
```

### Safety boundaries & defaults

- **Default max content URLs**: `--max-urls 50` (limits content GET fetch attempts; `/robots.txt` does not count toward this limit).
- **Opt-in for > 50 URLs**: Exceeding 50 requires the explicit `--allow-over-50` flag. Non-positive or non-integer values are rejected.
- **Deterministic rate limit**: 0.5 requests/second (at least 2.0s spacing between request starts).
- **Concurrency**: Fixed at 1; all outbound requests are strictly serialized.
- **Robots policy mandatory**: `/robots.txt` is fetched first using `SafeFetcher.fetch_robots()`. Crawling content proceeds only under `PARSE_AND_OBEY` or `CONTINUE_PUBLIC_ONLY` (404/410). Disallow, 401/403, 429, 5xx, or transport failures halt the run before content fetching.
- **Methods**: `GET` and `HEAD` only; the smoke crawl uses `GET`.
- **Zero authentication / cookies / JS / forms**: No credentials, persistent cookies, JavaScript execution, or form submission.
- **No external recursion**: Discovered external hosts (`EXTERNAL_REFERENCE`, `EXTERNAL_SERVICE`) and subdomains are registered with provenance but never fetched.
- **No document / asset bulk download**: Documents (`.pdf`, `.docx`, etc.) and assets (images, stylesheets, scripts) are classified and quarantined as `EXCLUDED` in the registry; they are never fetched.
- **Quarantined template junk**: Known template junk candidates (e.g. `shop.html`, `teachers.html`) are registered as `EXCLUDED` and not fetched.
- **Pause & resume durability**: A run can be stopped at any time (or via `--max-urls` or `Ctrl+C`, which exits code 130) and resumed safely by running the same command with the same `--db` and `--run-id`. `CrawlScheduler.recover_interrupted()` restores any interrupted fetches to `FAILED_RETRYABLE`. URLs marked `FAILED_RETRYABLE` (from 5xx responses or transport timeouts) are deferred to subsequent invocations rather than retried immediately in the same bounded run, and already `FETCHED` URLs are never refetched.
- **Offline discovery reports**: When `--reports-dir` is provided, all seven CRAWL-015 discovery report files are written upon clean completion.
- **Boundary note**: Smoke crawl is a bounded calibration and verification tool for Gate 2. It is **NOT** the full Gate 3 discovery command (`CRAWL-017` is the full discovery command). Do not claim production crawler completion.


## Controlled full discovery CLI (CRAWL-017)

`bit-crawler discover` executes the Gate 3 resumable full public discovery crawl
against `bitmesra.ac.in`.

> [!WARNING]
> **LIVE NETWORK REQUESTS**: The discover command makes real outbound network
> requests **ONLY** when the `--live` flag is explicitly provided. Without `--live`,
> the CLI prints the effective safety configuration and terminates nonzero immediately
> without sending any network traffic.

### Invocation example

```bash
bit-crawler discover \
  --live \
  --db data/crawler.db \
  --storage-root data/snapshots \
  --run-id discover-001 \
  --evidence-dir data/source/recon \
  --reports-dir data/reports \
  --seed https://bitmesra.ac.in/extra-seed \
  --max-pages-per-invocation 500
```

### Command arguments

- `--live` *(flag, required)* — Explicit acknowledgment to enable outbound network traffic.
- `--db <path>` *(path, required)* — Path to the SQLite database file (migrated automatically).
- `--storage-root <path>` *(path, required)* — Directory root for immutable content-addressed snapshots.
- `--run-id <str>` *(string, required)* — Alphanumeric/hyphen/underscore run identifier for snapshot storage and operator resume.
- `--evidence-dir <path>` *(path, required)* — Directory containing the 5 locked reconnaissance evidence files (`sitemap.xml`, `all_outlinks.csv`, `internal_all.csv`, `external_all.csv`, `list_mode_export.csv`).
- `--reports-dir <path>` *(path, required)* — Directory to write the 13 Gate 3 discovery report inventories upon run completion.
- `--seed <url>` *(string, optional, repeatable)* — Additional manual review seeds to register and include in discovery.
- `--max-pages-per-invocation <int>` *(integer, default: 500)* — Maximum content page fetches attempted in this invocation.

### Seed union & classification reconciliation

- **Comprehensive seed union**: Consumes all sources without duplication:
  - Official sitemap URLs (`sitemap.xml` via `import_recon_seeds`).
  - Reconnaissance outlinks (`all_outlinks.csv` via `import_recon_seeds`).
  - Canonical homepage seed (`https://bitmesra.ac.in/` with source `HOMEPAGE_MANUAL_SEED`).
  - Additional manual seeds passed via `--seed` with source `MANUAL_REVIEW_SEED`.
  - Discovered child links from crawled HTML pages (`CRAWLER_INTERNAL_LINK`).
  - Discovered redirect target URLs (`REDIRECT_DESTINATION`).
- **Deterministic classification reconciliation**:
  - All registered URLs are evaluated against CRAWL-014 `classify_url()`.
  - In-scope internal `PAGE` candidates remain in `PENDING` crawl state and are queueable.
  - Non-page candidates (`DOCUMENT`, `ASSET`, `EXTERNAL_REFERENCE`, `EXTERNAL_SERVICE`, `PROTECTED_SERVICE`, `LEGACY_TEMPLATE_JUNK_CANDIDATE`, `OTHER`) are reconciled into `EXCLUDED` state with reason metadata.
  - Non-pages are **never** scheduled, queued, or fetched.

### Resumability, safety & exit semantics

- **Bounded execution**: Stops cleanly when `--max-pages-per-invocation` is reached, emitting an `ACTIVE` queue status with remaining candidate count.
- **Operator resume**: Re-running with the same `--db` and `--run-id` automatically recovers any interrupted fetches, skips already `FETCHED` URLs, queues remaining `PENDING` and deferred `FAILED_RETRYABLE` candidates, and continues discovery.
- **Retry deferral**: Transient network timeouts and HTTP 5xx responses transition URLs to `FAILED_RETRYABLE` and are deferred until subsequent invocations, avoiding immediate tight retry loops.
- **Graceful interruption**: `Ctrl+C` prints an interruption notice, preserves durable SQLite state, and exits with code 130.
- **Queue exhaustion**: When no further pending or retryable candidates remain, reports `queue status: EXHAUSTED (complete)` and exits code 0.

### Gate 3 discovery report inventory (13 files)

Upon completion or pause, writes 13 byte-deterministic reports directly into `--reports-dir`:
1. `summary.json` — Comprehensive discovery counts, breakdown by classification, crawl state, route families, and Gate 3 metrics (`asset_count`, `protected_service_count`, `provenance_missing_count`, `unfetched_candidate_count`).
2. `statuses.csv` — URL counts across every `CrawlState`.
3. `route_families.csv` — URL counts across case-preserved route families with known/unknown flags.
4. `failures.csv` — URLs in error/failure/review states with error codes and HTTP statuses.
5. `documents.csv` — URLs classified as `DOCUMENT` (quarantined; never fetched).
6. `assets.csv` — URLs classified as `ASSET` (quarantined; never fetched).
7. `external_hosts.csv` — External hostnames and classifications (`external_reference` vs `external_service`).
8. `protected_services.csv` — URLs classified as `PROTECTED_SERVICE` (e.g. ERP, portals; never fetched).
9. `malformed_review.csv` — Unparseable or malformed URLs requiring human review.
10. `template_junk_candidates.csv` — Quarantined template junk candidate URLs with classification reasons.
11. `unfetched_candidates.csv` — Registered candidate URLs not yet fetched in this or prior runs.
12. `provenance_completeness.csv` — Audit log of any URLs missing provenance in `discoveries` (empty/header-only in clean runs).
13. `discovered_urls.csv` — Complete master inventory of all discovered URLs with classifications, crawl states, first/last seen timestamps, and fetch counts.


## Generic page extractor (CRAWL-019)

GenericPageExtractor is a deterministic, offline fallback extractor for public pages
that are not yet handled by a more specific route extractor. It uses the CRAWL-018
framework and the merged GenericPage contract.

- Extracts one reviewed main-body candidate without network or database access.
- Preserves complete sanitized bodyHtml plus complete whitespace-normalized plainText;
  no summarization, truncation, or LLM rewriting occurs.
- Preserves optional source-order breadcrumbs and classifies only links found inside
  the selected body fragment.
- Validates the supplied raw HTML SHA-256 before emitting provenance.
- Routes legacy "There is no published content" placeholders and body/title fallbacks
  to explicit review-required results instead of silently treating them as good copy.
- Tests include two byte-identical frozen Gate-3 HTML snapshots and synthetic
  sanitizer/link-classification edge cases.

CRAWL-019 does not implement department/profile/notice/program/news extraction and
does not complete Gate 4. Those remain later route-specific tickets.


## Department extractor (CRAWL-020)

`DepartmentExtractor` is a deterministic, offline extractor for top-level academic
department landing pages matching `/edudepartment/<campus-id>/<dept-id>` using the
CRAWL-018 extractor framework and the merged Department contract.

- **Authoritative route boundary**: Extracts only top-level academic department landing
  URLs (`^/edudepartment/[1-9][0-9]*/[1-9][0-9]*/?$`). Non-department families, `edudept`
  galleries, and `edudepartment` subroutes (`content`, `facultyList`, `course`, `faq`,
  `showach`) are strictly excluded from Department emission and rejected with `DepartmentExtractionError`.
- **Fidelity to source copy**: Preserves the complete, sanitized department overview container
  (`.course-des-tabs .tab-content`, with secondary `.card-body` fallback flagged for review).
  Global navigation, sidebars, latest news, and footer contacts are not mixed into `bodyHtml`.
  Truncation, summarization, and LLM rewriting are prohibited.
- **Source-backed contact extraction**: Contact evidence is extracted from `.footer-contact-desc`
  (normalized address for `location`, visible email pre text for `contactEmail`, and explicit
  trimmed phone number for `contactPhone`).
- **No invented relationships**: Fields like `campusIds`, `programIds`, `personIds`, `noticeIds`,
  `headPersonId`, `code`, and `summary` are omitted; cross-entity relationship resolution is deferred.
- **Evidence-backed tests**: Validated against exact frozen Gate-3 HTML snapshots for Architecture & Planning
  and Computer Science & Engineering, alongside extensive route rejection and sanitization suites.

CRAWL-020 does not implement profile/notice/program/news extraction (CRAWL-021+) and does not
claim Gate-4 completion.


## Public profile extractor (CRAWL-021)

`ProfileExtractor` is a deterministic, offline extractor for reviewed public faculty and
staff profile pages using the CRAWL-018 extractor framework and the merged Person contract.

- **Authoritative route boundary**: Extracts only exact, case-sensitive `/Show_profile/<pure-hex-token>`
  URLs matching `^/Show_profile/[0-9A-Fa-f]+$` with no query string. Based on Gate-3 frozen inventory
  evidence, 479 of 482 fetched HTTP-200 `Show_profile` URLs match this pure-hex boundary. The 3 non-hex
  slugs are conference/event titles and are strictly excluded from Person extraction. `facultyList`
  directories, `Display_My_Profile`, `Visit_Faculty_Page`, casing variants, extra segments, and query-bearing
  routes are rejected with `ProfileExtractionError`.
- **Fidelity to source copy**: Preserves the complete, sanitized primary profile container (`.stylepanel`)
  in `bodyHtml` and `contentSections[0]`. Truncation, summarization, and LLM rewriting are strictly prohibited.
  Late content panels (e.g. Sponsored Projects, Publications, Intellectual Property) remain intact.
- **Explicit public selector extraction**:
  - `title`: primary visible `#lblname`, secondary document `<title>` (mismatch triggers `MEDIUM` confidence and `REVIEW_REQUIRED` with reason `profile-name-title-mismatch`).
  - `designation`: visible normalized `#lbldesignation`.
  - `joinedDate`: parsed from `#lbljoining` by stripping leading `Joined Institute on :` prefix without ISO conversion or date guessing.
  - `qualifications`: visible normalized `#lblqualification`.
  - `emailAddresses`: visible normalized `#lblemailid` (omitting placeholders `-`).
  - `phoneNumbers`: examined in order from `#lblPhoneOff` and `#lblPhoneRes` (omitting placeholders `-`, deduplicating exact repeats preserving first occurrence).
  - `profileImageUrl`: `#imgFaculty` src resolved against source URL via `urljoin` without network fetching.
  - `officeAddress`: visible normalized `#lblAddP` (omitting `-`). `#lblAddRes` is residence data and is never mapped to `officeAddress` or any unsupported key.
  - `workExperience`: from `#PanelWE` (.card-body or panel text), stripping only one leading `Work Experience` label.
  - `researchAreas`: from `#PanelReasearch` (.card-body or panel text), stripping only one leading `Research Areas` label and preserving full source prose as a single list entry.
- **No cross-entity ID or private inference**: `role`, `departmentIds`, `campusIds`, and `summary` are never
  populated or inferred from department text, email domains, publications, or URLs.
- **Evidence-backed tests**: Validated against two exact frozen Gate-3 HTML snapshots (Dr. Abhijit Mustafi
  and Dr. Vandana Bhattacharjee) verifying exact SHAs, structured field accuracy, full body fidelity, and route rejection.

CRAWL-021 does not implement notice/program/news extraction (CRAWL-022+) and does not claim Gate-4 completion.


## Current-updates notice batch extractor (CRAWL-022)

`NoticeListingExtractor` and `BatchExtractorRegistry` implement deterministic offline batch extraction
of BIT Mesra current-update listing rows into normalized Notice entities, without pretending that
one listing page is a single Notice.

- **Batch list sources, not single pages**: Current-updates pages (`/updates/current/<positive-integer>`)
  are batch collections of independent notice items, not single-entity pages. Across the 7 frozen Gate-3
  pages (1, 4, 5, 7, 8, 10, 12), there are 686 total source rows and 682 unique exact (title, date, target) tuples.
- **Additive batch framework extension**: Introduces `BatchExtractorProtocol`, `BaseBatchExtractor`, and
  `BatchExtractorRegistry` in `bit_crawler.extractors` without altering the existing single-entity
  `ExtractorProtocol`, `BaseExtractor`, or `ExtractorRegistry` public behavior.
- **Route boundary**: Matches only exact, case-sensitive `/updates/current/[1-9][0-9]*/?$` paths without
  query strings and with route family `updates` (if present). Tender (`tender/*`, `Tender/*`),
  announcement (`announcement/*`), search (`search/updates/*`), and template-junk routes are rejected
  with `NoticeExtractionError`.
- **Row and date fidelity**:
  - `title`: normalized visible `.news-title a` text; empty title raises `NoticeExtractionError`.
  - `sourceDateLabel`: normalized visible `.news-date` text (e.g. `16-Sep-2026`).
  - `publishedAt`: intentionally omitted from date-only evidence because no timestamp/timezone exists;
    midnight UTC is never invented.
  - Missing date triggers `MEDIUM` confidence with `REVIEW_REQUIRED` reason `"notice-date-missing"`.
- **Target and attachment recovery**:
  - Target recovered from non-empty anchor `href` or deterministic parsing of `makePopUp(...)` onclick argument,
    resolved against the listing page URL via `urljoin`.
  - Targets are not fetched and documents/PDFs are not downloaded. Attachments are preserved exclusively as
    `sourceLinks` entries with classified `kind` (`internal`, `external`, `document`, `asset`, `other`).
  - If a target contains unencoded spaces or fails canonical normalization, the raw URL is preserved in
    `sourceLinks` as audit evidence with `kind="other"`, evaluated as `LOW` confidence and `REVIEW_REQUIRED`
    with reason `"notice-target-malformed"`.
  - Missing target triggers `LOW` confidence and `"notice-target-missing"` with `sourceLinks=[]`.
  - Unsafe target scheme (non-http/https) triggers `LOW` confidence and `"notice-target-unsafe-scheme"`
    with `sourceLinks=[]`.
- **Sanitized row bodyHtml**: Deep copy of each `.news-list-item` is sanitized to strip active tags
  (`script`, `style`, `noscript`, `template`), `on*` attributes (including `makePopUp` onclick),
  `srcdoc`, and dangerous URL schemes. `bodyHtml` and `contentSections[0]` contain the complete sanitized
  row HTML, representing the actual evidence present on the listing page.
- **Deduplication and convergence**:
  - Notice identity key is `normalized title + "\0" + sourceDateLabel + "\0" + target`.
  - Listing source URL is excluded from the canonical identity key, allowing notices to converge across listing pages.
  - Exact duplicate rows within a page (e.g. `Academic Calendar SP2026` in campus 10) are deduplicated,
    preserving the first occurrence in document order.
- **No invented relationships**: Fields like `summary`, `noticeNumber`, `documentIds`, `departmentIds`,
  `campusIds`, and `programIds` are not populated. Listing path numeric suffix is not a campusId.

CRAWL-022 does not implement program/event/news extraction (CRAWL-023+) and does not claim Gate-4 completion.


## Program detail extractor (CRAWL-023)

ProgramExtractor implements deterministic offline extraction of individual BIT Mesra
course and academic programme detail pages into normalized Program entities matching
packages/contracts/schemas/v1/program.schema.json.

- **Detail-only route boundary**: Emits Program entities ONLY for individual detail URLs
  matching case-sensitively ^/course/details/[1-9][0-9]*/(UG|PG)/[1-9][0-9]*/?$. Query
  strings are strictly rejected. If source.route_family is present, it must equal exactly
  "course".
- **Listing and index pages excluded**: Listing/index pages (/course/ug/<campus>,
  /course/pg/<campus>, /edudepartment/course/<campus>/<department>,
  /edudepartment/... navigation, /BIT_Course_Structure_Details...,
  /Display_Course_Details_9093KJh...) are deliberately rejected. Those are discovery/index
  templates and emitting them would duplicate or weaken the detail-page entity.
  One detail URL = one Program entity.
- **Title resolution**: Primary selector h1.about-desc extracts normalized visible title
  (HIGH confidence, ACCEPTED). Fallback selector .page-title strips prefix "Course Details - "
  and triggers MEDIUM confidence with REVIEW_REQUIRED reason "program-title-secondary-selector".
  Boilerplate <title> "Course Details" and URL paths are never used as program title.
- **Narrative and fragment preservation**:
  - Main narrative container [id$="dv_course_details"] is required and preserved in full without
    truncation or summarization.
  - Optional syllabus block .course-syllabus > .row.mt-50.mb-50 is included when containing
    meaningful content (links or visible text).
  - Optional auxiliary cards are identified by exact h3.acdn-title visible text in fixed programme
    order: Eligibility Criteria, Important Dates, Fee Structure.
  - Body HTML is the simple newline concatenation of sanitized fragments; contentSections preserves
    ordered 0..N-1 sections with exact source card headings where applicable.
- **Linked documents & source links**:
  - Discovered links are extracted in document order only from the selected programme fragments.
  - Syllabus PDFs and document links are preserved with kind="document". Links with literal spaces in
    paths that trigger MALFORMED with reason space_character are evaluated against DOCUMENT_EXTENSIONS
    to assign kind="document" without mutating or percent-encoding sourceLinks.url.
  - Admission detail links are preserved with classified kind (internal).
  - Extraneous page elements (HOD email, Send Enquiry, Quick Navigation, Current Updates, global header/footer)
    are strictly excluded.
- **No degreeLevel or relationship inference**: degreeLevel is intentionally omitted because
  route segment /PG/ conflates PG and Integrated programmes in Gate-3 evidence. Cross-entity fields
  such as departmentIds, campusIds, programCode, intake, duration, objectivesHtml, outcomesHtml,
  and summary are never derived or invented.
- **Exact frozen fixtures**: Verified against frozen Gate-3 HTML snapshots:
  - UG17 (Mechanical Engineering): https://bitmesra.ac.in/course/details/1/UG/17
    (989be680efed815408058cc2145baca234101530b747accca382ca8bad04e150)
  - PG107 (M.A. Liberal Arts): https://bitmesra.ac.in/course/details/1/PG/107
    (2ae3d7ac7333a6957b9b9ed2da53f9f5588e40857afa9b89f1c4da62a247db69)

CRAWL-023 does not implement event/news/achievement extraction (CRAWL-024+) and does not claim Gate-4 completion.


## Event, News, Achievement, and Publication extractors (CRAWL-024)

CRAWL-024 implements four deterministic offline route-specific extractors for Gate-3 evidence:

1. **`EventListingExtractor`** (`BaseBatchExtractor`):
   - **Route family**: `Show_Events`
   - **Path pattern**: `^/Show_Events/[1-9][0-9]*/[1-9][0-9]*/?$` (batch listing route emitting multiple `Event` entities).
   - **Candidate selector**: `.rs-latest-news .tab-content .news-list-item`.
   - **Fidelity**: Preserves losslessly complete row HTML in `bodyHtml`, date range in `.news-date` span, and department link in `sourceLinks`. Does not invent `startsAt`/`endsAt` timestamps or `location`/`locationLabel` values. Identity key incorporates source URL, row index, resolved detail target, and normalized title to retain distinct duplicate-looking rows.
   - **Fixture**: `https://bitmesra.ac.in/Show_Events/1/500` (`a613af88368f5a58a06682b347f6b281c6da6c3d20fb1ce27b9500d282b3aaef.html`), batch size 2.

2. **`NewsExtractor`** (`BaseExtractor`):
   - **Route family**: `Show_edu_news`
   - **Path pattern**: `^/Show_edu_news/[1-9][0-9]*/[1-9][0-9]*/[1-9][0-9]*/?$` (single detail route emitting one `News` entity).
   - **Selectors**: Title `#ContentPlaceHolder_MainBody_Edu_ctitle`, body `#ContentPlaceHolder_MainBody_Edu_lblPublishedContent`.
   - **Fidelity**: Preserves exact main detail body and embedded PDF links in `sourceLinks`. Excludes unrelated sidebar `.news-list-item` achievement rows and sidebar dates. Omits `publishedAt`/`sourceDateLabel` when absent from main detail.
   - **Fixture**: `https://bitmesra.ac.in/Show_edu_news/1/335/169` (`7233a790d4b8fbc2401181b144f84e098a1d1269b31b9d9c0fccdd1a35dca369.html`), HIGH / ACCEPTED.

3. **`AchievementExtractor`** (`BaseExtractor`):
   - **Route family**: `achievement`
   - **Path pattern**: `^/achievement/details/[1-9][0-9]*/[1-9][0-9]*/?$` (single detail route emitting one `Achievement` entity).
   - **Selectors**: Title `#ContentPlaceHolder_Main_body_Main_Content_Body_Content_ctitle`, content `#ContentPlaceHolder_Main_body_Main_Content_Body_Content_lblPublishedContent`.
   - **Fidelity**: Preserves image-dominant body markup (`img src`) and exact title without inventing prose or captions. Does not use generic document title "Achievement Details" as entity title. If content node is absent, retains sanitized title element in `bodyHtml` with `MEDIUM` / `REVIEW_REQUIRED` reason `"achievement-content-selector-missing"`.
   - **Fixture**: `https://bitmesra.ac.in/achievement/details/1/281` (`fcec049d93dd9bcc3012f9de1f5349da925e3672ec5998d13e220f966874392f.html`), HIGH / ACCEPTED.

4. **`PublicationListingExtractor`** (`BaseBatchExtractor`):
   - **Route family**: `publication`
   - **Path pattern**: `^/publication/Details/[1-9][0-9]*/[1-9][0-9]*/?$` (case-sensitive capital `D` in `Details`; batch listing route emitting multiple `Publication` entities).
   - **Accordion selectors**: Category cards `#accordion > .card`, heading `.card-header .acdn-title`, records `.card-body ul.custombullet-list > li`.
   - **Completeness & Fidelity**: Preserves all 113 publication records across 3 categories (38 Other Journals, 27 Non-paid Scopus Journals, 48 SCI/SSCI Journals) in DOM order without deduplication. `title` and `citationText` set to complete whitespace-normalized visible text. `authorsText` extracted from first non-empty `<b>`, `yearLabel` extracted from last non-empty `<b>` after authors (omitted when absent). `categoryLabel` preserved on entity and content section heading.
   - **Fixture**: `https://bitmesra.ac.in/publication/Details/1/51` (`07fdd598a8f0a619852382607e452b3a91fb9d28365b30be9d07e0df72b9db6b.html`), 113 Publication entities.

CRAWL-024 completes the planned route-specific extractor sequence for Gate 4. Gate 4 itself remains open until final review and coverage measurement are complete. CRAWL-025 remains the future Gate-6 exporter.


## Extractor framework (CRAWL-018)


`bit_crawler.extractors` provides the deterministic, offline foundation for content
extraction before route-specific parsing begins in CRAWL-019+.

- **Deterministic offline framework**: Pure Python execution with zero live network
  requests, zero database operations or migrations, zero CLI commands, and zero ERP/auth handling.
- **Pydantic models**: `pydantic>=2.9,<3` enforces strict runtime type validation, frozen
  immutability, including deep-frozen normalized result payloads, and alias-based JSON serialization for extraction inputs and outputs.
- **ExtractionSource model**: Immutable container for raw extraction evidence (`source_url`,
  `source_snapshot_id`, `source_sha256`, `raw_html`, and optional `route_family`). Preserves
  caller URL spelling, hex hash casing, and raw HTML bytes without normalization or mutation.
- **Mandatory source provenance**: `SourceProvenance` and `build_source_provenance()` mirror the
  canonical `common.schema.json` `sourceProvenance` contract. Requires caller-injected, timezone-aware
  timestamps and serializes exactly to contract camelCase keys (`sourceUrl`, `sourceSnapshotId`,
  `sourceSha256`, `extractedAt`, `extractorId`, `extractorVersion`, `verification`).
- **Confidence & review state semantics**: Explicit pipeline quality metadata (`ExtractionConfidence`:
  `high`, `medium`, `low`; `ExtractionReviewState`: `accepted`, `review-required`). Enforces strict
  invariants: `accepted` results must have zero review reasons; `review-required` must supply at
  least one non-empty machine-readable reason. Review states are never inferred from arbitrary thresholds.
- **ExtractionResult model**: Immutable result holding the canonical `EntityType`, the owned normalized
  deeply immutable entity payload mapping with required provenance, quality confidence, and review state. `to_contract_dict()`
  recursively thaws a fresh JSON-compatible dict/list copy so serialization callers cannot mutate internal state.
- **Extractor protocol & base class**: `ExtractorProtocol` runtime-checkable interface defining
  metadata (`extractor_id`, `extractor_version`, `entity_type`) and `extract(source, *, extracted_at)`.
  `BaseExtractor` provides reusable provenance boilerplate reduction without HTML parsing or guessing.
- **Deterministic extractor registry**: `ExtractorRegistry` manages extractors in deterministic
  registration order, rejects duplicate IDs and malformed extractors, delegates extraction, and verifies
  result contracts (validating that emitted `entity_type` and provenance metadata match registered
  extractor identity and input source).
- **Canonical contracts remain read-only**: Shared JSON Schemas in `packages/contracts` remain the
  immutable single source of truth. The crawler framework validates against them offline without redefining
  or mutating contract schemas.
- **No route parsing or LLM rewriting**: CRAWL-018 establishes framework architecture only; actual
  route-specific HTML extraction begins in CRAWL-019+. Official text is never rewritten by an LLM.
- **Downstream consumers**: Web and mobile lanes consume normalized content downstream through the
  snapshot exporter (CRAWL-025).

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

## Gate-5 migration ledger generation (CRAWL-025B)

The generate-migration-ledger command creates a deterministic CONTRACT-004
ledger from a read-only crawler database plus normalized-snapshot-v2.json.

- One canonical record is emitted per normalized in-scope legacy public URL.
- Static assets and ordinary external references remain link evidence and are
  not misrepresented as legacy page migrations.
- Terminal HTTP 404 evidence becomes BROKEN_LEGACY.
- Protected and recognized external services become explicit EXTERNAL_SERVICE
  handoffs; no private/authenticated functionality is copied.
- Exact observed redirect destinations are preserved as REDIRECT mappings but
  remain PENDING until final new-route review.
- Specialized one-to-one normalized entities receive conservative proposed
  MIGRATE routes; ambiguous/generic/document/template/server-error cases stay
  REVIEW rather than receiving fabricated IA decisions.
- No duplicate groups, archive decisions, or editorial removals are invented.
- The crawler database is opened in SQLite read-only mode and no network
  activity occurs.

Example:

    bit-crawler generate-migration-ledger       --db <crawler.db>       --snapshot <normalized-snapshot-v2.json>       --output <migration-ledger.json>       --generated-at <timezone-aware-ISO8601>

## Gate-6 migration parity report (CRAWL-026)

The `migration-parity` command performs a deterministic, strictly read-only
comparison of the crawler inventory, normalized snapshot, and CONTRACT-004
migration ledger.

- Every in-scope legacy URL must have exactly one ledger identity; REVIEW counts
  as covered but remains visibly unresolved.
- Missing, unexpected, or duplicate ledger URLs are reported explicitly.
- Snapshot and ledger source-evidence identities must match.
- MIGRATE entity references must resolve to normalized entities and agree with
  entity provenance.
- Every normalized entity must link back to at least one migration-ledger source.
- The report emits action counts, unresolved REVIEW counts, explicit
  discrepancies, and machine-readable PASS/FAIL checks.
- PASS may be `COMPLETE_WITH_REVIEW`; this proves mechanical coverage, not
  editorial approval of unresolved migration decisions.
- The crawler database is opened read-only and no network activity occurs.

Example:

    bit-crawler migration-parity \
      --db <crawler.db> \
      --snapshot <normalized-snapshot-v2.json> \
      --ledger <migration-ledger.json> \
      --output <migration-parity-report.json> \
      --generated-at <timezone-aware-ISO8601>

## Notes

- Runtime dependencies `httpx`, `beautifulsoup4`, `lxml`, and `pydantic` are declared.
- Live network access is disabled by default. CRAWL-009 introduces controlled
  HTTP capability only when explicitly enabled through validated FetchConfig;
  automated tests make no live network requests.
- The registry tables (`crawl_runs`, `urls`, `discoveries`) and link graph table (`links`) exist;
  crawler business tables (`snapshots`) belong to future schema migrations.
- URL normalization (`bit_crawler.normalization`) exists and is identity-only;
  sitemap parsing (`bit_crawler.sitemap`) is offline and deterministic;
  scope policy (`bit_crawler.scope`) evaluates boundaries deterministically
  and offline; robots policy (`bit_crawler.robots`) interprets robots outcomes
  offline; HTTP fetching (`bit_crawler.http`) is safe and offline-by-default;
  snapshot storage (`bit_crawler.snapshots`) is immutable, content-addressed, and offline;
  link extraction (`bit_crawler.links`) is pure, deterministic, and offline;
  link graph persistence (`bit_crawler.link_graph`) is pure, deterministic, and offline;
  scheduler (`bit_crawler.scheduler`) is pure, deterministic, and offline;
  URL classification registry (`bit_crawler.classification`) is pure, deterministic, and offline;
  discovery reports (`bit_crawler.reports`) are pure, deterministic, and offline;
  crawl orchestration and live smoke command belong to CRAWL-016+;
  extractor framework (`bit_crawler.extractors`) is pure, deterministic, and offline.
- Test discovery is configured in `pyproject.toml` (`testpaths`, `pythonpath`)
  and works without IDE-specific setup.
- CRAWL-024A generic page meaningful-selector recovery:
  - Gate-4 full-corpus coverage audit exposed empty-first-selector bug;
  - GenericPage now chooses first MEANINGFUL reviewed selector, not first merely-present node;
  - body fallback remains LOW/REVIEW_REQUIRED;
  - truly textless wrappers still fail closed and are NOT fabricated;
  - CRAWL-024B handles evidence-backed document/PDF wrappers separately;
  - Gate 4 remains open pending corrected coverage audit.
- CRAWL-024B Document Wrapper Recovery Extractor:
  - post-CRAWL-024A audit of 2,475 fetched HTML sources identified 74 evidence-backed document wrappers (`/view/files/*` PDF wrappers, `/tender/files/*` PDF and DOC/DOCX wrappers);
  - dedicated `DocumentWrapperExtractor` converts valid document wrappers into normalized `Document` entities, preserving wrapper provenance and resolved `originalUrl`;
  - no binary fetching and no invented MIME type, byte size, SHA-256, or body text metadata;
  - object `type` attribute is deliberately ignored because Gate-3 evidence proves DOCX wrappers falsely claim `type="application/pdf"`;
  - non-document shells (2 external Google-app iframe shells and 1 textless virtual-tour shell) are NOT documents and remain explicit Gate-5 `EXTERNAL_SERVICE`/`REVIEW` candidates;
  - Gate 4 remains open pending recovery of remaining dedicated-extractor failures and re-audit.
- CRAWL-025 Normalized Snapshot Exporter:
  - Deterministic, fully offline export pipeline bridging frozen Gate-3 HTML snapshots and the v2 normalized public-content dataset.
  - Conforms strictly to authoritative `packages/contracts/schemas/v2/normalized-snapshot.schema.json` and `packages/contracts/manifest.json`.
  - Main snapshot envelope (`normalized-snapshot-v2.json`):
    - `snapshotKind`: `"bit-mesra-public-content-snapshot"`
    - `schemaVersion`: `2`
    - `generator`: `{"id": "bit-crawler-normalized-exporter", "version": "1.0.0"}`
    - `compatibility`: `{"contractVersion": 1, "minimumReaderContractVersion": 1, "snapshotSchemaVersion": 2, "minimumReaderSnapshotSchemaVersion": 2}`
    - `sources`: `{"runId": ..., "evidenceManifestSha256": ..., "generatedAt": ..., "evidenceLabel": ...}`
    - `entities`: All 11 v2 collections are populated (`campuses`, `departments`, `programs`, `people`, `notices`, `events`, `news`, `achievements`, `publications`, `documents`, `genericPages`).
  - Empty `campuses` collection: Gate-3 crawl evidence contains no dedicated campus route or extractor; `campuses` is emitted as `[]` to satisfy schema constraints without inventing data.
  - Route-specific dispatch & fallback policy:
    - Dedicated routes dispatch to their respective extractors (`document-wrapper`, `department`, `profile`, `program`, `news`, `achievement`, `notice`, `event`, `publication`).
    - Unmatched HTML pages fall back to `GenericPageExtractor`.
    - If a dedicated route extractor fails or raises an error, it fails closed: it is recorded as an `extraction_error` in `normalization-review.json` and deliberately does NOT fall back to `GenericPage`.
  - Review retention:
    - Entities marked `REVIEW_REQUIRED` (e.g. generic pages with boilerplate titles or ambiguous content) are preserved in the main snapshot entities collection AND simultaneously tracked in `normalization-review.json` for manual or downstream review.
  - Companion sidecars:
    - `normalization-review.json`: detailed item-level ledger of all review-required entities, extraction errors, and empty batch extractions, with full source URL, run ID, and reason metadata.
    - `normalization-summary.json`: aggregate statistics detailing source counts, successful/failed counts, per-collection entity counts, review status counts, and publication timestamps.
  - Offline, read-only, deterministic execution:
    - SQLite database is opened in strict read-only URI mode (`file:... ?mode=ro`); no writes, WAL checkpoints, or mutations occur.
    - Snapshots are fetched directly from immutable, content-addressed `SnapshotStore`. Missing or corrupt bodies fail closed with invariant errors.
    - Deterministic sorting: sources ordered by `(normalized_url, id)`, entities within each collection sorted deterministically by primary identity, JSON serialized canonically (sorted keys, 2-space indent, trailing newline).
    - Transactional publication: outputs are written to temporary files in the target directory and published atomically; any failure triggers rollback restoring prior targets if `--overwrite` was specified, or leaves zero partial files.
    - Emits purely public-content entities with zero private or authenticated data.
  - CLI usage:
    ```bash
    bit-crawler export-normalized \
      --db <path/to/crawler.db> \
      --storage-root <path/to/snapshots> \
      --run-id <run-id> \
      --output-dir <path/to/dist> \
      --generated-at <RFC3339-timestamp> \
      --evidence-manifest-sha256 <64-char-hex> \
      [--snapshot-version <version>] \
      [--evidence-label <label>] \
      [--overwrite]
    ```
    Live crawling flags (`--live`) are rejected.
  - Source-integrity policy (CRAWL-025A):
    - Default source-integrity policy is strict and remains fail-closed: a missing or hash-corrupt immutable snapshot body aborts publication.
    - Explicit review policy quarantines only missing/corrupt immutable snapshot bodies into normalization-review.json as source_integrity_error; no entity is emitted from damaged evidence.
    - Review mode never treats damaged evidence as valid content and does not claim parity. Completeness work should prefer an explicitly provenance-linked recovered/derived evidence set when a public source can be safely re-observed.
  - CRAWL-026 consumes the normalized snapshot and migration ledger through the separate `migration-parity` command described above.


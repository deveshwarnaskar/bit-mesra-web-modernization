---
title: "BIT Mesra Public Web Modernization - Master Architecture and Delivery Specification"
subtitle: "Enterprise-grade prototype, migration, crawler, content, frontend, and operating plan"
author: "Project architecture package"
date: "2026-09-22"
toc: true
toc-depth: 3
geometry: margin=0.7in
fontsize: 9pt
papersize: a4
---

# Document status

**Version:** 1.0  
**Status:** Architecture baseline for implementation  
**Primary audience:** project owner, AI Coder A (crawler/data), AI Coder B (frontend), future BIT technical reviewers  
**Prototype status:** unofficial modernization prototype; not an official BIT Mesra system  
**Production authority:** none until BIT Mesra explicitly authorizes technical integration

This document is deliberately prescriptive. The two implementation workers are assumed to have limited reasoning ability. They should execute tickets, not invent architecture. If a ticket conflicts with this document, the worker must stop and ask the project owner.

# 1. Executive summary

The project will build a **content-complete public website modernization prototype** for BIT Mesra while keeping protected transactional systems separate. The prototype will preserve the exact public source content as captured from the official website, normalize the information into reusable entities, reorganize navigation and discovery, and render it through a modern Next.js frontend.

The first phase does **not** replace or crawl authenticated student, staff, ERP, fee, grade, attendance, or administrative systems. Those remain external/protected services. The public website can link to them and, in a later authorized production phase, integrate through approved APIs or single sign-on.

The core migration rule is:

```text
SOURCE EVIDENCE
    -> RAW SNAPSHOT
    -> NORMALIZED CONTENT
    -> INFORMATION ARCHITECTURE
    -> PRESENTATION
```

No AI model may rewrite official facts during ingestion. Source text remains traceable to its original URL and snapshot hash.

# 2. Reconnaissance evidence baseline

The architecture is based on the uploaded BIT sitemap and Screaming Frog reconnaissance exports dated 2026-09-22.

## 2.1 Source files

| File | Purpose | SHA-256 |
|---|---|---|
| `sitemap.xml` | official sitemap snapshot | `e59520c9cf24809f70f9d18197c6e38e0cdff42909710cf2004ea07f9a9cbadb` |
| `list_mode_export.csv` | sitemap URL audit | `d94df5bf730159efa0cf8f5b9bcbdf0e3139eb497a1b72f1730e696f8f849851` |
| `internal_all.csv` | recursive internal crawl sample | `36bb5a1d19334c903d6ea946f607bdb8483451c7817a4a5eb6a3c4fb3a98931e` |
| `external_all.csv` | external URL sample | `4f93e5c9d018a941ba46b761424029443b842a5c46835300a0679894b688e18e` |
| `all_outlinks.csv` | source-destination link graph sample | `98bd0fe495549a69614382c2df63fc893ff02e39263846bca623e553f22da056` |

These files must be copied into the repository under an immutable evidence folder. They must never be edited in place.

## 2.2 Exact measured findings

| Measure | Value |
|---|---:|
| Sitemap records | 190 |
| Unique sitemap locations | 187 |
| Sitemap records with populated `lastmod` | 34 |
| Sitemap records with empty `lastmod` | 156 |
| Clearly malformed concatenated sitemap URLs | 7 |
| Exact duplicate sitemap locations | 3 |
| Sitemap audit HTTP 200 rows | 175 |
| Sitemap audit HTTP 500 rows | 8 |
| Sitemap audit no-response rows | 7 |
| Successful sitemap pages canonicalized to homepage | 153 |
| Sitemap pages reported indexable | 22 |
| Recursive crawl internal URLs processed | 456 |
| Recursive crawl HTML URLs | 298 |
| Recursive crawl PDF URLs | 61 |
| Recursive crawl images | 82 |
| Recursive crawl JavaScript files | 8 |
| Recursive crawl CSS files | 3 |
| Internal 200 responses | 335 |
| Internal 404 responses | 84 |
| Internal 500 responses | 12 |
| Internal 502 responses | 12 |
| Internal 301 responses | 10 |
| Internal timeout/no-response | 3 |
| Successful HTML pages in crawl sample | 180 |
| Successful HTML pages reported indexable | 70 |
| Successful HTML pages canonicalized to homepage | 110 |
| Outlink rows captured | 32,028 |
| Unique outlink destinations | 4,389 |
| Unique main-domain destinations before normalized dedupe | 3,681 |
| Unique normalized main-domain destinations | 3,658 |
| Main-domain destinations not fetched by the 500-URL sample | 3,206 |
| Normalized main-domain destinations overlapping sitemap | 59 |
| Unique external destinations | 708 |
| Unique external hostnames | 147 |

A conservative link-graph classifier currently identifies 1,532 page-like main-domain candidates, 498 document destinations, 881 asset destinations, and at least 747 unique destinations matching an explicit generic-template filename set. Those generic-template destinations appear in 2,869 link instances. These classification numbers are discovery heuristics, not migration decisions.

## 2.3 Major current-state risks discovered

1. **Sitemap incompleteness.** The sitemap is not a complete inventory of public content. The link graph exposes route families such as `/Show_profile/` and `/updates/` that are absent from the sitemap seed.
2. **Malformed sitemap records.** Several entries concatenate two complete URLs.
3. **Duplicate and parallel legacy routes.** The same logical content appears under multiple route generations.
4. **Canonical-tag defect.** Large portions of successfully loaded content identify the homepage as canonical instead of themselves.
5. **Template-remnant pollution.** Generic routes such as `shop.html`, `cart.html`, `teachers.html`, `blog.html`, and related template files are repeated in many URL contexts and contribute to broken links.
6. **Large document estate.** PDFs and uploaded documents are substantial enough to require a first-class document model.
7. **External-system dependency.** The site links to ERP, alumni, conference, forms, research references, social platforms, journal sites, and other third-party systems.
8. **Mixed route generations and casing.** The crawler must preserve raw URLs and avoid destructive normalization assumptions.

# 3. Scope

## 3.1 In scope for the prototype

- public homepage and public navigation
- public admissions information
- public academic programmes
- public academic departments
- public faculty/person profiles that are already accessible without login
- public research information
- public placement information
- public notices, news, events, achievements, publications, tenders, and public documents
- public campus and facility information
- public directories and contacts
- public external-service links
- search and filtering over normalized public content
- source provenance and migration review mode
- sitemap, redirects, metadata, accessibility, and performance for the new prototype
- content parity reporting against discovered public source URLs

## 3.2 Explicitly out of scope until BIT authorization

- student or staff login scraping
- authenticated ERP navigation
- grades, attendance, fee records, private admissions data, private placement data
- password handling
- credential collection
- form submission to protected systems
- penetration testing
- bypassing robots, authentication, rate limits, or access controls
- production DNS or SSL changes
- production database access
- production CMS replacement
- production SSO

## 3.3 Lossless public-content fidelity invariant

The modernization is governed by a strict normative principle: **lossless public-content fidelity**.

1. **Complete in-scope public-content parity target**:
   The modernization target is complete parity with all in-scope official public content discovered across BIT Mesra web properties. No public fact, section, profile detail, course structure, document link, notice text, or policy text may be dropped to make modernization faster or simpler.

2. **Prohibition of silent shortening, summarization, and AI rewriting**:
   There are explicit rules for no silent shortening/summarization/AI rewriting: ingestion, normalization, rendering, and mobile adaptation must never silently omit, abbreviate, summarize, simplify, or AI-rewrite official BIT public content. Generating synthetic summaries or LLM rewrites as a substitute for official body copy is strictly forbidden across all extraction pipelines, data layers, web templates, and mobile screens.

3. **Visual and UX modernization boundary**:
   Modernization of layout and presentation—including visual grouping, hierarchy, card compositions, typography, responsive multi-column layouts, animations and transitions, search interfaces, and accessibility features—is permitted only when content completeness, factual meaning, semantics, accessibility, and source provenance remain intact. Presentation changes must never alter factual meaning or remove text.

4. **Provenance and auditable completeness**:
   Every normalized entity, document reference, and rendered view must store and retain complete source provenance (canonical URL, snapshot ID, content hash, extraction timestamp, and extractor version) and sufficient source-derived representation to audit exact content completeness mechanically and manually against raw snapshots.

5. **Human-reviewed editorial decisions**:
   Any editorial rewrite, condensation, or removal must be a separate human-reviewed migration and editorial decision with recorded provenance in the migration ledger, never an automated ingestion or extraction default.

6. **Disposition of quarantined content**:
   Broken links, template artifacts, junk candidates, protected portals, and external systems may be quarantined according to reviewed Gate-5 migration dispositions (`MIGRATE`, `REDIRECT`, `ARCHIVE`, `EXTERNAL_SERVICE`, `BROKEN_LEGACY`, `REVIEW`), not silently lost.

7. **First-class documents and source links**:
   All official PDF publications, tender notices, syllabus documents, and institutional links remain first-class, source-aware entities with tracked provenance.

8. **Measurable web and mobile parity**:
   Parity between web and mobile public-content coverage must be measurable, verified, and reported, not assumed.

# 4. Quality attributes

The target is not "microservices for the sake of microservices." The target is a maintainable institutional platform with strong boundaries.

| Attribute | Requirement |
|---|---|
| Accuracy | public content remains source-traceable; no AI rewriting during ingestion |
| Safety | no authenticated/private crawling; low-rate GET/HEAD only |
| Maintainability | typed contracts, isolated modules, tests, documented decisions |
| Reusability | frontend depends on repository interfaces, not hard-coded JSON imports |
| Migration safety | every legacy URL receives a recorded disposition |
| Accessibility | target WCAG 2.2 AA for the new public interface |
| SEO | unique canonical URLs, metadata, redirect plan, generated sitemap |
| Performance | server rendering by default, minimized client JS, image optimization |
| Auditability | source URL, snapshot time, hash, extractor version, verification state |
| Recoverability | immutable recon evidence, resumable crawl, deterministic imports |
| Operability | CI checks, release checklist, logs, health checks in later production |

# 5. System context

```text
PUBLIC USERS
    |
    v
NEW PUBLIC WEB EXPERIENCE
    |
    +--> normalized public content snapshot (prototype)
    |
    +--> search provider
    |
    +--> external/protected service links
           |
           +--> ERP
           +--> admissions account systems
           +--> placement portal
           +--> alumni portal
           +--> webmail

MIGRATION PIPELINE
    |
    +--> sitemap seed
    +--> Screaming Frog recon seeds
    +--> controlled custom crawl
    +--> route classification
    +--> extractors
    +--> normalized entities
    +--> parity and migration map

FUTURE AUTHORIZED PRODUCTION
    |
    +--> BIT CMS/API adapter
    +--> approved integration gateway
    +--> existing protected systems
```

# 6. Technology baseline

Do not pin speculative major versions in architecture documents. Pin exact versions in the repository lockfiles when implementation begins.

- Frontend: Next.js App Router, React, strict TypeScript
- Styling: Tailwind CSS plus a small project design-token layer
- Package manager: `pnpm`
- Python crawler: Python 3.12+
- Python HTTP: `httpx`
- Parsing: `beautifulsoup4` plus `lxml`
- Python models: `pydantic`
- Prototype crawler database: SQLite
- Production content database: PostgreSQL only after authorized integration requires it
- Frontend runtime content contract: TypeScript interfaces plus JSON Schema
- Unit tests: `pytest` and `vitest`
- Component tests: React Testing Library
- Browser tests: Playwright
- Accessibility automation: axe integration in browser tests
- Python lint/format: Ruff
- TypeScript lint: ESLint
- CI: GitHub Actions
- Deployment for prototype: preview hosting such as Vercel, with an explicit unofficial-prototype banner

# 7. Repository architecture

Use one monorepo initially.

```text
bit-mesra-web-modernization/
|
+-- README.md
+-- CONTRIBUTING.md
+-- pnpm-workspace.yaml
+-- package.json
+-- .editorconfig
+-- .gitignore
+-- .env.example
+-- .github/
|   +-- workflows/
|   |   +-- ci-web.yml
|   |   +-- ci-crawler.yml
|   |   +-- ci-contracts.yml
|   +-- pull_request_template.md
|
+-- apps/
|   +-- web/
|       +-- app/
|       +-- components/
|       +-- features/
|       +-- lib/
|       +-- styles/
|       +-- tests/
|
+-- services/
|   +-- crawler/
|       +-- crawler/
|       |   +-- cli.py
|       |   +-- config.py
|       |   +-- db.py
|       |   +-- models.py
|       |   +-- sitemap.py
|       |   +-- normalize_url.py
|       |   +-- scope.py
|       |   +-- robots.py
|       |   +-- fetcher.py
|       |   +-- raw_store.py
|       |   +-- link_extractor.py
|       |   +-- classifier.py
|       |   +-- scheduler.py
|       |   +-- extractors/
|       |   +-- normalizers/
|       |   +-- reports/
|       +-- migrations/
|       +-- tests/
|       +-- pyproject.toml
|
+-- packages/
|   +-- contracts/
|   |   +-- schemas/
|   |   +-- src/
|   +-- ui/
|   +-- config/
|
+-- data/
|   +-- source/
|   |   +-- recon/2026-09-22/
|   +-- crawl/              # gitignored raw crawl bodies
|   +-- normalized/         # generated; policy decided per size
|   +-- manifests/
|   +-- reports/
|
+-- docs/
|   +-- MASTER_SPEC.md
|   +-- RECON_EVIDENCE.md
|   +-- INFORMATION_ARCHITECTURE.md
|   +-- CONTENT_MODEL.md
|   +-- CRAWLER_SPEC.md
|   +-- FRONTEND_SPEC.md
|   +-- MIGRATION_SPEC.md
|   +-- SECURITY.md
|   +-- ACCESSIBILITY.md
|   +-- OPERATIONS.md
|   +-- ADR/
|
+-- scripts/
+-- fixtures/
+-- .gitignore
```

`data/source/recon/2026-09-22/` must contain read-only copies of the five recon files and a `CHECKSUMS.sha256` file.

# 8. Gate-based delivery plan

No gate is complete because code "looks okay." Each gate has objective exit criteria.

## Gate 0 - Evidence lock and project charter

**Objective:** preserve reconnaissance and freeze scope before code.

**Inputs:** five uploaded recon files, this master spec.

**Work:**
- create repository
- copy recon files into immutable evidence folder
- add SHA-256 checksums
- add scope and non-goals
- add AI worker rules
- create GitHub branch and PR policy

**Exit criteria:**
- evidence hashes match this document
- `main` contains docs only
- no crawler or frontend production code yet
- project owner confirms public-only boundary

## Gate 1 - Repository foundation and contracts

**Coder A:** crawler skeleton, SQLite migrations, URL registry tests.  
**Coder B:** Next.js skeleton, strict TypeScript, route shells, `ContentRepository` contract.

**Exit criteria:**
- Python lint and tests pass
- frontend lint and build pass
- shared JSON Schema package exists
- neither worker modifies the other's owned directories

## Gate 2 - Deterministic discovery crawler

**Objective:** build a safe, resumable public URL discovery engine.

**Coder A:** sitemap parser, seed importer, URL identity rules, scope policy, robots policy, fetcher, raw store, link graph, scheduler, content-type classifier.

**Coder B in parallel:** design tokens, layout primitives, header/footer shell, accessible navigation prototype using fixture data only.

**Exit criteria:**
- all crawler unit tests pass
- live network mode is disabled by default
- explicit `--live` flag required
- rate defaults are 0.5 requests/sec, concurrency 1
- no POST/form/auth code exists
- local fixture crawl completes deterministically
- 50-URL controlled live smoke crawl can be run and paused/resumed

## Gate 3 - Complete public discovery inventory

**Objective:** discover the public information estate without downloading unnecessary assets.

**Inputs:** sitemap seeds, homepage seed, normalized destinations from `all_outlinks.csv`.

**Crawler policy:**
- fetch public HTML page candidates
- record PDFs/documents but defer body download
- record images but do not fetch during discovery
- ignore CSS/fonts for content discovery
- preserve external links without recursive crawling
- quarantine known template-junk filenames

**Exit criteria:**
- crawl queue reaches exhausted, excluded, or review-required state
- every stored URL has discovery provenance
- every internal candidate has a classification
- route-family inventory generated
- failure report generated
- no authenticated/private URLs were crawled

## Gate 4 - Content contracts and route-specific extraction

**Objective:** convert raw pages into typed source-traceable entities.

**Coder A:** extractor registry and route-family extractors.  
**Coder B:** entity page templates driven by fixtures matching the same contracts.

**Contract requirements:**
- Contracts must have enough fields, structural detail, and provenance metadata to represent complete official content, body text, metadata, and outbound documents/links without forcing summaries, truncation, or information loss.
- Summary-only representations are strictly prohibited for full entity copy; schemas must accommodate complete source copy while allowing clean presentation layers. (Normative requirements only; CONTRACT-002 defines schemas).

**Exit criteria:**
- core entities have JSON Schema and TypeScript/Python models
- every normalized record has provenance
- exact source HTML/text is not rewritten by LLMs
- contracts support complete content and provenance representation without forcing summaries or truncation
- extractor confidence and review status are stored
- representative pages from each route family pass fixture tests

## Gate 5 - Information architecture and migration mapping

**Objective:** decide where each logical content item belongs in the new experience.

**Outputs:**
- new navigation tree
- audience navigation
- clean route scheme
- `legacy_url -> target_route/action` ledger
- archive/review policy
- duplicate candidate groups

**Exit criteria:**
- every discovered legacy page URL has one disposition: `MIGRATE`, `REDIRECT`, `ARCHIVE`, `EXTERNAL_SERVICE`, `BROKEN_LEGACY`, or `REVIEW`
- no URL is silently dropped
- deletion decisions are not made on behalf of BIT; uncertain items remain `REVIEW`

## Gate 6 - Content parity alpha

**Objective:** render the normalized snapshot through the modern frontend.

**Coder A:** snapshot export and parity reports.  
**Coder B:** real entity templates, search shell, filters, review mode.

**Exit criteria:**
- all normalized entities can render
- every rendered entity shows source provenance in review mode
- no hard-coded institutional facts inside React components
- all internal new-site links resolve
- unresolved migration count is visible in dashboard
- content parity checks explicitly detect missing or shortened content, missing links or documents, and web/mobile divergence
- parity report is measurable and reproducible against discovered public source evidence

## Gate 7 - Search, UX, accessibility, SEO, and performance

**Exit criteria:**
- keyboard navigation works
- automated accessibility checks pass agreed thresholds
- unique titles and canonical URLs generated
- sitemap generated from new routes
- redirects are machine-readable from migration ledger
- search indexes entity content, not raw page shells
- performance budgets are measured and documented

## Gate 8 - QA, security, resilience, and release candidate

**Exit criteria:**
- unit, integration, contract, and e2e tests green
- dependency and secret scanning green
- no private/authenticated source data in repository
- broken-link report reviewed
- content parity report reviewed
- zero unknown route families among in-scope migrated content
- prototype banner and disclaimer present

## Gate 9 - Demo release

**Outputs:**
- preview web deployment
- installable/testable mobile release candidate
- migration dashboard
- source review mode
- architecture PDF/MD
- 5-minute demo script
- known-limitations list

**Exit criteria:** project owner can demo without development tools and can trace any shown fact back to a BIT source URL.

## Gate 10 - Authorized BIT technical discovery

Only after BIT expresses interest.

Request:

- current source repository access
- staging environment
- current CMS/content authoring workflow
- database/API documentation as necessary
- hosting architecture
- DNS/SSL ownership
- publishing roles
- backup and rollback process
- accessibility/security requirements
- analytics requirements

No production change is made in this gate.

## Gate 11 - Production integration pilot

Replace `SnapshotContentRepository` with an authorized production adapter. Prefer APIs/CMS over browser scraping. Add staging, RBAC, audit trails, content approval workflow, monitoring, and production-grade storage.

## Gate 12 - Production cutover

Requires approved cutover plan, rollback plan, redirect map, content freeze window, backup confirmation, smoke tests, monitoring, and named BIT owners.

## Gate 13 - Operations

Scheduled maintenance, dependency updates, accessibility checks, uptime monitoring, content quality reports, backup restoration drills, and periodic link integrity reviews.

# 9. Parallel worker model

The two AI workers may run at the same time only when their ownership boundaries do not overlap.

```text
PROJECT OWNER
    |
    +--> Coder A branch: crawler/<ticket-id>
    |       owns services/crawler/**
    |       owns crawler tests and generated reports
    |
    +--> Coder B branch: web/<ticket-id>
            owns apps/web/** and packages/ui/**

Shared contracts change only through a dedicated contract ticket.
```

## 9.1 Never do this

- both workers on the same branch
- both workers modifying `packages/contracts` simultaneously
- worker A editing frontend because "it was convenient"
- worker B editing crawler parsing logic
- direct commits to `main`
- asking either worker to "make it enterprise grade" without a ticket

## 9.2 Safe parallel lanes

| Gate | Coder A | Coder B |
|---|---|---|
| 1 | crawler foundation | web foundation |
| 2 | discovery crawler | design system + shell |
| 3 | live discovery + reports | fixture-based templates |
| 4 | extractors + normalization | entity templates |
| 5 | migration mapping tooling | navigation + route rendering |
| 6 | snapshot/parity | integrated content UI |
| 7 | search index/data QA | accessibility/SEO/performance UI |
| 8 | crawl/data regression tests | e2e/security-facing frontend checks |

At the end of each gate both workers stop. The owner reviews results before the next gate starts.

## 9.3 Mobile application lane

The modernization includes an official public mobile application as a first-class deliverable (mobile first-class). The mobile app and web experience share the same normalized source of truth. The Expo + React Native mobile app is a core pitch and deliverable, not a wrapper, web view, or secondary demo.

The mobile app is not a second content system and does not crawl BIT independently. It consumes the exact same reviewed normalized public-content contracts, data structures, and provenance as the web application. No independent mobile crawler is permitted, and no manually duplicated institutional facts may exist between web and mobile.

Architecture:

- framework: Expo + React Native + strict TypeScript;
- navigation: Expo Router;
- application root: `apps/mobile/**`;
- branch prefix: `mobile/MOB-###-short-name`;
- data access: repository/adapter boundary aligned to reviewed shared contracts;
- prototype data: synthetic fixtures first, then the exact same normalized snapshot published for the web experience;
- production data: authorized BIT CMS/API adapter after Gate 10 technical discovery;
- no independent mobile crawler;
- no manually duplicated institutional facts between web and mobile;
- no legacy-site WebView as primary architecture;
- protected services: external deep links only.

Complete parity and mobile-native UX:

The mobile application has a target of complete in-scope public-content parity with the web experience, tracking web content coverage completely unless a specific mobile-form-factor exception is explicitly reviewed and approved in the architecture ledger. Mobile-native UX patterns are encouraged: mobile-appropriate bottom/tab navigation, clean card hierarchies, responsive views, deep links, native share actions, offline caching, and optional push notifications (only after an authorized source/API and privacy model are reviewed). Cached content must retain snapshot/version identity so stale content is detected rather than silently presented as current.

Official ERP student destination:

- Official URL: `https://erpportal.bitmesra.ac.in/`
- The official ERP portal is the primary authenticated destination for students.
- Both web and mobile applications must provide a prominent "Student Login / ERP" entry point (e.g., in primary navigation, account surfaces, or student service menus).
- Opening ERP is strictly an external handoff or deep link to the official portal in the device browser or external system handler.
- Strictly prohibited on mobile and web:
  - Strictly no fake login / login imitation (do NOT build a replacement or fake login form);
  - Strictly no credential collection (do NOT collect, store, or proxy ERP credentials);
  - Strictly no authenticated ERP scraping (do NOT scrape authenticated ERP pages);
  - Strictly no authenticated WebView (do NOT embed authenticated ERP inside a WebView as a pseudo-native login);
  - Do NOT imply single sign-on (SSO) exists unless BIT explicitly authorizes and provides it.
- ERP remains protected/external for crawler and content-migration purposes while being prominently accessible in the product UI as an external destination. Other public sections remain fully visible; ERP does not replace public content or navigation.
- Any future API/SSO integration requires separate Gate-10+ technical discovery and explicit BIT authorization (possible in later gates, but not promised or implemented now).

Planned mobile ticket sequence:

- MOB-001 - Expo/React Native foundation and local run baseline
- MOB-002 - navigation shell, accessibility baseline, and public route map
- MOB-003 - fixture content repository/adapter aligned to shared contracts
- MOB-004 - fixture-driven mobile home
- MOB-005 - academics, department, and programme views
- MOB-006 - public people/directory views
- MOB-007 - notices, events, news, and public documents
- MOB-008 - research, campuses, admissions, placements, contacts
- MOB-009 - search, deep links, loading/error/offline states
- MOB-010 - normalized snapshot adapter and parity checks
- MOB-011 - accessibility/performance/security hardening
- MOB-012 - Expo Go/development-build validation and Android APK release
  candidate

Mobile implementation may proceed in parallel only when its changed paths do
not overlap an active shared-contract ticket. Shared types remain controlled by
dedicated `CONTRACT-*` tickets.

Gate alignment:

- Gate 3: MOB-001/002 may establish a synthetic fixture-only shell.
- Gate 4: MOB-003..008 align to frozen evidence-backed contracts.
- Gate 6: MOB-009/010 integrate the same normalized public snapshot.
- Gates 7-8: MOB-011 performs quality hardening.
- Gate 9: MOB-012 produces a testable mobile release candidate alongside the
  web demo.
- Gates 10-13: any live production API, push-notification, analytics, account,
  store-release, or managed backend integration requires BIT authorization and
  the relevant platform credentials/ownership.

# 10. Git and PR rules

- `main` is release-quality and should be protected when repository settings permit it.
- Each ticket gets one branch.
- Branch names: `crawler/CRAWL-###-short-name`, `web/WEB-###-short-name`, `mobile/MOB-###-short-name`, `contracts/CONTRACT-###-short-name`.
- One ticket per PR unless the architect explicitly groups them.
- No generated raw crawl HTML in Git.
- Lockfiles are committed.
- Dependency changes require a reason in the PR.
- PR body must contain: objective, files changed, tests run, results, assumptions, known limitations.
- The AI worker must never merge its own PR.

Commit examples:

```text
feat(crawler): add sitemap parser
feat(web): add department template shell
test(crawler): cover malformed sitemap input
fix(web): preserve keyboard focus in mobile navigation
```

# 11. Crawler architecture

## 11.1 Safety rules

Default configuration:

```yaml
live_network_enabled: false
allowed_hosts:
  - bitmesra.ac.in
host_aliases:
  www.bitmesra.ac.in: bitmesra.ac.in
follow_subdomains: false
methods:
  - GET
  - HEAD
concurrency: 1
requests_per_second: 0.5
timeout_seconds: 20
max_retries: 2
submit_forms: false
authentication: false
cookies: disabled_by_default
javascript_rendering: false
```

The crawler must refuse to run live unless the user passes an explicit command-line flag such as `--live`.

## 11.2 Robots policy

```text
robots HTTP 200 -> parse and obey
robots 404/410    -> record missing; continue with public-only policy
robots 401/403    -> stop host and mark review-required
robots 429        -> stop/back off
robots 5xx        -> stop host and require human review
network failure   -> require review after retries
```

No code may silently convert robots failures into unrestricted crawling.

## 11.3 URL identity rules

Store both `raw_url` and `normalized_url`.

Normalization may:

- lowercase scheme and hostname
- map `www.bitmesra.ac.in` to identity host `bitmesra.ac.in`
- remove URL fragments
- remove default ports
- normalize percent-encoding only when semantics are preserved

Normalization must **not** by default:

- lowercase the path
- remove query parameters such as `cid`, `pid`, `deptid`
- reorder or drop unknown query parameters
- rewrite trailing-slash semantics without redirect evidence
- repair malformed legacy URLs silently

Malformed source URLs receive `review_required` plus a suggested repair field; the raw value stays immutable.

## 11.4 Discovery seed sources

Every seed has provenance:

- `official_sitemap`
- `recon_outlink_export`
- `homepage_manual_seed`
- `crawler_internal_link`
- `redirect_destination`
- `manual_review_seed`

One normalized URL may have many discovery sources.

## 11.5 Discovery content policy

| Type | Discovery action |
|---|---|
| HTML | fetch and parse if in scope |
| PDF | register document; body download deferred |
| DOC/DOCX/XLS/XLSX/PPT/PPTX | register document; body download deferred |
| image | register asset; no fetch during discovery |
| CSS/font | ignore for content discovery |
| JS | record if linked; no execution during initial discovery |
| external URL | register external reference; no recursive crawl |
| protected/login URL | register external/protected service; no crawl |

## 11.6 State machine

```text
DISCOVERED
   -> PENDING
   -> QUEUED
   -> FETCHING
      -> FETCHED
      -> FAILED_RETRYABLE -> QUEUED
      -> REVIEW_REQUIRED
      -> EXCLUDED
```

A crashed process must resume without duplicating completed requests.

## 11.7 Core crawler tables

```sql
CREATE TABLE crawl_runs (
  id INTEGER PRIMARY KEY,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  config_json TEXT NOT NULL,
  status TEXT NOT NULL
);

CREATE TABLE urls (
  id INTEGER PRIMARY KEY,
  raw_url TEXT NOT NULL,
  normalized_url TEXT NOT NULL UNIQUE,
  host TEXT NOT NULL,
  path TEXT NOT NULL,
  query TEXT,
  classification TEXT NOT NULL DEFAULT 'unknown',
  crawl_state TEXT NOT NULL DEFAULT 'pending',
  http_status INTEGER,
  content_type TEXT,
  final_url TEXT,
  content_hash TEXT,
  first_seen_at TEXT NOT NULL,
  last_seen_at TEXT NOT NULL,
  fetched_at TEXT,
  fetch_count INTEGER NOT NULL DEFAULT 0,
  error_code TEXT,
  error_detail TEXT
);

CREATE TABLE discoveries (
  id INTEGER PRIMARY KEY,
  url_id INTEGER NOT NULL,
  source_type TEXT NOT NULL,
  source_ref TEXT,
  parent_url_id INTEGER,
  discovered_at TEXT NOT NULL,
  UNIQUE(url_id, source_type, source_ref)
);

CREATE TABLE links (
  id INTEGER PRIMARY KEY,
  source_url_id INTEGER NOT NULL,
  destination_raw TEXT NOT NULL,
  destination_url_id INTEGER,
  anchor_text TEXT,
  rel TEXT,
  target TEXT,
  is_internal INTEGER NOT NULL,
  discovered_at TEXT NOT NULL
);

CREATE TABLE snapshots (
  id INTEGER PRIMARY KEY,
  url_id INTEGER NOT NULL,
  crawl_run_id INTEGER NOT NULL,
  fetched_at TEXT NOT NULL,
  storage_path TEXT NOT NULL,
  sha256 TEXT NOT NULL,
  status_code INTEGER NOT NULL,
  content_type TEXT
);
```

Add indexes for `normalized_url`, `crawl_state`, `classification`, `host`, and `http_status`.

## 11.8 Raw snapshot storage

```text
data/crawl/<run-id>/
+-- html/
|   +-- aa/<sha256>.html
+-- metadata/
|   +-- aa/<sha256>.json
+-- manifests/
    +-- urls.jsonl
```

Store by content hash to deduplicate identical bodies. Never use raw URLs as filenames.

## 11.9 Template-junk quarantine

Maintain a version-controlled pattern list. Initial evidence-based candidates include:

```text
teachers.html
teachers-single.html
shop.html
shop-details.html
cart.html
blog.html
blog-details.html
gallery.html
gallery2.html
gallery3.html
courses.html
courses2.html
courses-details.html
events.html
events-details.html
index2.html
index3.html
index4.html
error-404.html
```

Classification is `legacy_template_junk_candidate`, not automatic deletion. Preserve discovery evidence and count affected sources.

## 11.10 Route-family registry

The current recon exposes these major page-candidate route families:

- `edudepartment`: 494 unique page-candidate destinations
- `show`: 187 unique page-candidate destinations
- `Other-Department-Pages`: 172 unique page-candidate destinations
- `content`: 149 unique page-candidate destinations
- `course`: 85 unique page-candidate destinations
- `view`: 55 unique page-candidate destinations
- `achievement`: 33 unique page-candidate destinations
- `Show_profile`: 32 unique page-candidate destinations
- `Visit-Other-Department`: 31 unique page-candidate destinations
- `campus`: 31 unique page-candidate destinations
- `admission`: 24 unique page-candidate destinations
- `publication`: 22 unique page-candidate destinations
- `tender`: 22 unique page-candidate destinations
- `Show_Events`: 22 unique page-candidate destinations
- `Show`: 19 unique page-candidate destinations
- `Show_edu_news`: 15 unique page-candidate destinations
- `search`: 15 unique page-candidate destinations
- `edudept`: 11 unique page-candidate destinations
- `updates`: 10 unique page-candidate destinations
- `downloads`: 10 unique page-candidate destinations
- `events`: 10 unique page-candidate destinations
- `Show_Brochure_Details`: 6 unique page-candidate destinations
- `display`: 6 unique page-candidate destinations
- `Content`: 5 unique page-candidate destinations
- `Other_Department_Pages`: 5 unique page-candidate destinations

These counts are discovery evidence, not final entity counts. Route matching must be case-sensitive by default because the source uses multiple casing variants.

# 12. Extractor architecture

All extractors implement one interface and return typed results plus confidence and warnings.

```python
class ExtractionResult(BaseModel):
    entity_type: str
    source_url: str
    source_hash: str
    extractor_id: str
    extractor_version: str
    confidence: float
    warnings: list[str]
    payload: dict

class Extractor(Protocol):
    def supports(self, page: SourcePage) -> bool: ...
    def extract(self, page: SourcePage) -> ExtractionResult: ...
```

Initial extractors:

- `GenericContentExtractor`
- `DepartmentExtractor`
- `FacultyProfileExtractor`
- `ProgramExtractor`
- `NoticeExtractor`
- `AdmissionExtractor`
- `EventExtractor`
- `AchievementExtractor`
- `PublicationExtractor`
- `TenderExtractor`
- `ContactExtractor`
- `DocumentIndexExtractor`
- `ExternalServiceExtractor`

Extractor selection uses route family first, then DOM evidence. Never select an extractor solely from page title text.

# 13. Normalized content model

## 13.1 Base entity

```ts
interface SourceProvenance {
  sourceUrl: string;
  sourceSnapshotId: string;
  sourceSha256: string;
  extractedAt: string;
  extractorId: string;
  extractorVersion: string;
  verification: 'automatic' | 'human-reviewed' | 'bit-verified';
}

interface BaseEntity {
  id: string;
  slug: string;
  entityType: string;
  title: string;
  summary?: string;
  bodyHtml?: string;
  provenance: SourceProvenance[];
  status: 'current' | 'archive' | 'review';
  tags: string[];
  audienceIds: string[];
}
```

## 13.2 Core entities

- Campus
- Department
- Program
- Person
- FacultyProfile
- AdministrativeUnit
- Notice
- News
- Event
- Achievement
- Publication
- ResearchProject
- Document
- Facility
- Contact
- PolicyOrRegulation
- ExternalService
- GenericPage

## 13.3 Relationship model

Use explicit IDs, not copied content:

```text
Campus -> Departments
Department -> Programs
Department -> People
Department -> Notices
Department -> Publications
Program -> Departments
Notice -> Campuses / Departments / Programs / Audiences
Document -> source pages / related entities
Person -> Department / Campus
```

One notice may appear in many views without duplicate records.

# 14. Information architecture

Proposed top-level public navigation:

```text
About
Admissions
Academics
Research & Innovation
Campus Life
Placements & Careers
News & Events
Campuses
```

Audience shortcuts:

```text
Prospective Students
Current Students
Faculty & Staff
Researchers
Recruiters
Alumni
```

Utility links:

```text
Search
Directory
Notices
Downloads
Student ERP [external/protected]
Webmail [external/protected]
Alumni [external/protected]
Placement portal [external/protected]
```

## 14.1 Proposed clean route families

```text
/about/[slug]
/admissions
/admissions/[audience-or-level]
/academics/programs
/academics/programs/[slug]
/academics/departments/[slug]
/faculty/[slug]
/research/[slug]
/notices
/notices/[slug]
/events
/events/[slug]
/news/[slug]
/documents
/campuses/[slug]
/directory
/search
```

Do not finalize specific legacy-to-new routes until Gate 5 migration mapping.

# 15. Legacy migration ledger

Every discovered legacy public URL receives one action.

```ts
type MigrationAction =
  | 'MIGRATE'
  | 'REDIRECT'
  | 'ARCHIVE'
  | 'EXTERNAL_SERVICE'
  | 'BROKEN_LEGACY'
  | 'REVIEW';
```

Required fields:

```text
legacy_url
normalized_legacy_url
source_status
entity_id
action
target_route
reason
duplicate_group_id
review_status
review_notes
```

No item can disappear from reports merely because it looks obsolete.

# 16. Frontend architecture

## 16.1 Rules

- Server Components by default.
- Client Components only for interactions such as filters, menus, search UI, or stateful widgets.
- No institutional content hard-coded into JSX.
- All content is obtained through a `ContentRepository` interface.
- Metadata is generated from the entity model.
- Every detail route has a unique canonical.
- Unknown content never renders as silently empty; show an explicit fallback or review state.
- Visual and UX modernization (modern layout hierarchy, card groupings, typography, animations, responsive design, search, accessibility) is permitted only when content completeness, factual meaning, semantics, accessibility, and provenance remain intact. Presentation changes must never alter factual meaning or remove text.
- Primary navigation, home surfaces, and student-service surfaces may surface "Student Login / ERP" prominently as an external link/handoff to the official portal (`https://erpportal.bitmesra.ac.in/`). ERP is easily accessible without replacing public content or navigation. Strictly no fake login / login imitation, no credential collection/storage/proxying, no authenticated ERP scraping, and no authenticated WebView.

## 16.2 Content repository contract

```ts
export interface ContentRepository {
  getSiteSettings(): Promise<SiteSettings>;
  getCampuses(): Promise<Campus[]>;
  getDepartments(): Promise<Department[]>;
  getDepartment(slug: string): Promise<Department | null>;
  getPrograms(): Promise<Program[]>;
  getProgram(slug: string): Promise<Program | null>;
  getPeople(filters?: PeopleFilters): Promise<Person[]>;
  getPerson(slug: string): Promise<Person | null>;
  getNotices(filters?: NoticeFilters): Promise<Notice[]>;
  getNotice(slug: string): Promise<Notice | null>;
  getEvents(filters?: EventFilters): Promise<Event[]>;
  getEvent(slug: string): Promise<Event | null>;
  getDocuments(filters?: DocumentFilters): Promise<Document[]>;
  search(query: string): Promise<SearchResult[]>;
}
```

Adapters:

```text
Prototype: SnapshotContentRepository -> normalized snapshot
Future:    BitCmsContentRepository   -> approved BIT API/CMS
```

Components are forbidden from importing `data/*.json` directly.

## 16.3 Feature modules

```text
features/
+-- admissions/
+-- academics/
+-- departments/
+-- faculty/
+-- notices/
+-- events/
+-- research/
+-- search/
+-- directory/
+-- campuses/
+-- review-mode/
```

## 16.4 Design system

Create tokens for:

- typography scale
- spacing scale
- radii
- borders
- focus state
- color roles
- layout widths
- breakpoints

Do not copy visual styling from the current site mechanically. Use BIT-approved branding only when the prototype is clearly labelled unofficial and later seek brand approval.

# 17. Search architecture

Use a provider abstraction.

```ts
interface SearchProvider {
  search(input: SearchInput): Promise<SearchResult[]>;
}
```

Prototype options may use a generated local index. Production may use PostgreSQL full-text search or a dedicated search service after volume and operational needs are known.

Index fields:

- title
- exact names
- body text
- aliases
- entity type
- campus
- department
- program
- audience
- tags
- publication date

Search results must point to normalized entity routes, not arbitrary legacy HTML URLs.

# 18. Documents and assets

Documents are first-class content.

```ts
interface DocumentEntity extends BaseEntity {
  originalUrl: string;
  mimeType?: string;
  byteSize?: number;
  publishedDate?: string;
  relatedEntityIds: string[];
  sourcePageUrls: string[];
  archiveStatus: 'current' | 'archive' | 'review';
}
```

Prototype default: link to official BIT document URL and keep provenance. Do not bulk republish copyrighted or obsolete material under the prototype domain without reason.

Later authorized migration can mirror approved documents into object storage with hash validation and malware scanning.

# 19. Protected and external systems

External/protected services are modeled explicitly:

```ts
interface ExternalService {
  id: string;
  name: string;
  url: string;
  serviceType: string;
  authenticationRequired: boolean;
  owner?: string;
  notes?: string;
}
```

The public frontend and mobile app may link to these systems.

### Official ERP Portal Invariant

The official BIT Mesra ERP portal is the primary authenticated student destination:
- **Official URL:** `https://erpportal.bitmesra.ac.in/`

**Architectural distinction:**
The ERP system remains strictly **protected and external** for crawler, ingestion, and content-migration purposes. At the same time, it is intentionally **prominent in the product UI** on both web and mobile as an external authenticated destination.

**Required UX and interaction behavior:**
- Prominent "Student Login / ERP" entry point surfaced in web primary navigation, mobile navigation/drawer, home screens, and student-service directories.
- Opening ERP is always an external handoff or deep link that navigates to `https://erpportal.bitmesra.ac.in/` in the user's browser or system handler.
- Other public sections remain fully visible; ERP does not replace public content or navigation.

**Strict security and architectural prohibitions:**
- Strictly no fake login / login imitation (do NOT build a replacement or fake login form);
- Strictly no credential collection (do NOT collect, store, or proxy ERP credentials);
- Strictly no authenticated ERP scraping (do NOT scrape authenticated ERP pages);
- Strictly no authenticated WebView (do NOT embed authenticated ERP in a WebView as a pseudo-native login);
- Do NOT imply single sign-on (SSO) exists unless BIT explicitly authorizes and provides it;
- Do NOT proxy private session tokens or authenticated cookies.

**Future integration boundary:**
Any future API or single sign-on (SSO) integration requires separate Gate-10+ technical discovery, formal BIT authorization, and official BIT infrastructure cooperation. The prototype preserves this technical possibility for later authorized phases without promising or implementing it now.

# 20. Security architecture

Prototype:

- no authentication
- no secrets exposed to client code
- no production API credentials
- no private data
- dependency scanning
- secret scanning
- CSP appropriate to used assets
- safe external links with clear destination behavior
- sanitization of imported HTML before rendering
- no `dangerouslySetInnerHTML` without a centralized sanitizer boundary
- strictly no fake login / login imitation
- strictly no credential collection, storage, or proxying
- strictly no authenticated WebView
- strictly no authenticated ERP scraping or private-session proxying

Future production:

- HSTS
- CSP with nonce/hash strategy as needed
- `X-Content-Type-Options: nosniff`
- restrictive `Referrer-Policy`
- frame restrictions using CSP `frame-ancestors`
- audited secret manager
- RBAC for CMS/editor functions
- audit logs for publishing
- backup and restore tests
- rate limiting on write/search APIs as appropriate

# 21. Accessibility

Target WCAG 2.2 AA for the new public web UI.

Required checks:

- logical heading hierarchy
- landmarks
- skip link
- visible keyboard focus
- no keyboard traps
- accessible mobile navigation
- sufficient color contrast
- text alternatives for meaningful images
- decorative images ignored appropriately
- accessible form labels and errors
- table headers and captions where needed
- reduced-motion consideration
- zoom/reflow checks
- link purpose understandable in context

Automated axe checks do not replace manual keyboard and screen-reader spot checks.

# 22. SEO and URL quality

Required:

- one canonical per new public page, normally self-referencing
- unique page titles
- unique/appropriate descriptions for important landing/detail pages
- generated XML sitemap from approved new routes
- intentional robots file in production
- 301 redirects from retired legacy routes
- no redirect chains
- correct 404/410 behavior
- structured data only where semantically valid
- archive pages separated from current content where useful

The current homepage-canonical pattern must never be copied.

# 23. Performance

Default frontend policy:

- server render first
- minimize client JavaScript
- lazy load non-critical interactive modules
- optimize image dimensions and formats
- use caching for immutable snapshot content
- avoid shipping giant search datasets to every route
- set measurable Core Web Vitals targets during Gate 7
- record baseline and regression budgets in CI where practical

# 24. Testing architecture

## 24.1 Crawler tests

- URL normalization unit tests
- sitemap parser tests
- robots policy tests
- scope tests
- HTTP retry/backoff tests with mocked server
- content type tests
- raw snapshot hash tests
- resume/idempotency tests
- link extraction tests
- route classifier fixture tests
- extractor fixture tests
- parity report tests

Live requests must never be required for unit test success.

## 24.2 Frontend tests

- repository adapter contract tests
- component unit tests
- route rendering tests
- metadata tests
- filter/search tests
- keyboard navigation tests
- axe checks
- Playwright journeys
- broken internal link crawl against preview

## 24.3 Golden fixtures

Keep a small reviewed fixture corpus from representative source pages. Fixtures contain only public content and should be minimal enough for repository use.

# 25. CI/CD

Minimum GitHub Actions checks:

```text
ci-crawler
  -> install Python
  -> ruff check
  -> pytest

ci-web
  -> install Node/pnpm
  -> eslint
  -> typecheck
  -> unit tests
  -> build

ci-contracts
  -> validate JSON Schemas
  -> ensure generated TypeScript/Python contract fixtures agree
```

Do not run live crawls on every CI event. Live crawling is a manually initiated operational task.

# 26. Review mode and migration dashboard

The prototype should include a development/demo-only review mode.

For each migrated page show:

- source URL
- snapshot time
- source hash
- entity type
- extractor/version
- verification status
- legacy URL disposition
- new route
- warnings

Migration dashboard:

- discovered URLs
- fetched URLs
- documents
- external links
- template-junk candidates
- broken legacy responses
- normalized entities
- mapped legacy URLs
- unresolved review items

This is a major trust feature for the BIT webmaster.

# 27. Observability and operations

Prototype:

- structured build/test logs
- crawler run summaries
- deterministic error reports

Future production:

- request logs with privacy-aware retention
- error tracking
- uptime checks
- synthetic checks for critical public journeys
- deployment markers
- content publication audit logs
- alerting and ownership

# 28. Definition of done for the prototype

The prototype is not done because the homepage looks modern.

It is done only when:

- recon evidence is preserved
- public discovery crawl completes under defined scope
- route families are classified
- protected systems were not crawled
- normalized entities are source-traceable
- every discovered legacy page has a migration disposition
- web and mobile content surfaces render through repository/adapter interfaces
- mobile and web consume the same normalized public-content source of truth
- review mode can trace content to source
- internal new-site links pass
- accessibility baseline passes
- canonical/metadata behavior passes
- tests and build pass
- known limitations are documented
- the site is clearly labelled as an unofficial prototype

# 29. AI ticket protocol

Every worker prompt must contain all of the following:

```text
TASK ID
TITLE
OBJECTIVE
WHY THIS TASK EXISTS
PREREQUISITES
FILES ALLOWED
FILES FORBIDDEN
INPUT CONTRACT
OUTPUT CONTRACT
ALGORITHM / RULES
EDGE CASES
TESTS REQUIRED
ACCEPTANCE CRITERIA
COMMANDS TO VERIFY
WHAT TO RETURN
STOP CONDITIONS
```

The worker must stop if:

- required input is absent
- it needs to edit forbidden files
- it wants to add a dependency not named by the ticket
- acceptance criteria are ambiguous
- a test fails for a reason outside its ticket
- it detects a security/private-data concern

# 30. Initial dependency order

```text
Gate 0
  owner: create repo and add docs/evidence

Gate 1 parallel
  Coder A: CRAWL-001 -> CRAWL-004
  Coder B: WEB-001 -> WEB-004

Gate 2 parallel
  Coder A: CRAWL-005 -> CRAWL-014
  Coder B: WEB-005 -> WEB-010

STOP / REVIEW

Gate 3
  Coder A runs discovery and inventory
  Coder B continues fixture templates only

STOP / REVIEW

Gate 4+
  contracts become shared integration point
```

# 31. What the project owner does next

1. Create a new GitHub repository named `bit-mesra-web-modernization` or equivalent.
2. Do not initialize it with application code generated by an AI wizard.
3. Add the documents from this architecture pack.
4. Add the five recon evidence files under `data/source/recon/2026-09-22/`.
5. Add `CHECKSUMS.sha256` using the hashes in this document.
6. Commit as `docs: add architecture baseline and reconnaissance evidence`.
7. Create branch `crawler/CRAWL-001-foundation` for Coder A.
8. Create branch `web/WEB-001-foundation` for Coder B.
9. Give each worker only its playbook plus the specific ticket.
10. Run both workers in parallel.
11. Do not merge either result until tests are shown.
12. Bring both PRs/results back to the high-reasoning reviewer for review.
13. Merge only after Gate 1 exit criteria pass.
14. Continue one gate at a time.

# 32. Production architecture after authorization

Do not build this prematurely, but keep the adapter boundaries ready.

```text
Internet
   |
CDN / WAF
   |
Next.js public frontend
   |
API/BFF
   +--> Content/CMS API
   +--> Search
   +--> approved integration adapters
            +--> ERP APIs
            +--> admissions services
            +--> placement services

Content platform
   +--> PostgreSQL or existing BIT data store
   +--> document/object storage
   +--> editor RBAC
   +--> approval workflow
   +--> audit log
```

The final CMS vendor and backend technology must be selected only after BIT technical discovery. Do not force a new database if existing institutional systems can expose stable APIs.

# Appendix A - Worker response format

Every worker returns:

```text
TASK: <id>
STATUS: complete | blocked

SUMMARY
<short description>

FILES CHANGED
<paths>

TESTS RUN
<command and result>

ASSUMPTIONS
<none or explicit list>

KNOWN LIMITATIONS
<none or explicit list>

REQUESTED ARCHITECTURE CHANGES
none
```

# Appendix B - Pull request checklist

- [ ] Ticket ID in title
- [ ] Only allowed files changed
- [ ] No unrelated formatting churn
- [ ] Tests added/updated
- [ ] Tests pass
- [ ] Lint passes
- [ ] Build passes where applicable
- [ ] No secret/private data
- [ ] No unexplained dependency additions
- [ ] Assumptions documented
- [ ] Screenshots only when relevant
- [ ] Architecture changes explicitly approved

# Appendix C - Evidence hashes

```text
e59520c9cf24809f70f9d18197c6e38e0cdff42909710cf2004ea07f9a9cbadb  sitemap.xml
d94df5bf730159efa0cf8f5b9bcbdf0e3139eb497a1b72f1730e696f8f849851  list_mode_export.csv
36bb5a1d19334c903d6ea946f607bdb8483451c7817a4a5eb6a3c4fb3a98931e  internal_all.csv
4f93e5c9d018a941ba46b761424029443b842a5c46835300a0679894b688e18e  external_all.csv
98bd0fe495549a69614382c2df63fc893ff02e39263846bca623e553f22da056  all_outlinks.csv
```

# Appendix D - Architecture decisions to keep open

These are intentionally not decided yet:

- final production CMS vendor
- final production database topology
- SSO provider/integration
- exact hosting provider
- whether BIT keeps or replaces current backend templates
- document mirroring policy
- analytics vendor
- search engine beyond the provider interface
- production cache/CDN details

Those decisions require BIT's actual technical environment and ownership requirements.

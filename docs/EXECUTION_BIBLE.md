---
title: "BIT Mesra Public Web Modernization - Enterprise Execution Bible"
subtitle: "Operational delivery control, gate sequencing, worker DAG, review policy, and future production roadmap"
version: "1.0"
date: "2026-09-22"
status: "Operational control baseline"
---

# 0. Purpose and authority

This document is the **operational execution authority** for the BIT Mesra Public Web Modernization project.

It does **not** replace `docs/MASTER_SPEC.md`.

The authority order is:

1. `docs/MASTER_SPEC.md` - formal architecture, scope, security boundary, content model, crawler policy, frontend architecture, and Gate 0-13 definitions.
2. `docs/EXECUTION_BIBLE.md` - exact operational sequence, worker ownership, ticket dependency graph, gate entry/exit procedure, review process, rollback/recovery, and future execution plan.
3. `docs/AI_CODER_A_PLAYBOOK.md` - implementation rules for crawler/data worker.
4. `docs/AI_CODER_B_PLAYBOOK.md` - implementation rules for frontend worker.
5. Current approved ticket - narrow implementation instructions for one task only.
6. Worker conversational memory - **never authoritative**.

If these conflict, workers must stop. The project owner and architecture reviewer resolve the conflict before implementation continues.

This project remains an **unofficial public-website modernization prototype** unless and until BIT Mesra explicitly authorizes production integration.

---

# 1. What is already defined in the architecture

The formal master specification already contains:

- the public-only scope and protected-system exclusions;
- the source-evidence -> raw snapshot -> normalized content -> information architecture -> presentation pipeline;
- repository boundaries and technology baseline;
- Gate 0 through Gate 13;
- gate objectives and exit criteria;
- the two-worker parallel model;
- branch and PR rules;
- crawler safety defaults;
- content-provenance requirements;
- normalized entity concepts;
- migration dispositions;
- prototype and future production architecture.

What it intentionally does **not** freeze is every future implementation detail before evidence exists.

Examples that must remain evidence-driven:

- final DOM selectors;
- final route-family extractor rules;
- final content entity field sets;
- exact migration mappings;
- exact redirect table;
- final production CMS/API adapter;
- production infrastructure topology;
- final DNS, SSL, RBAC, SSO, database, analytics, and monitoring configuration.

This Execution Bible fills the operational gap without inventing unsupported future facts.

---

# 2. Current project status ledger

Status date: **2026-09-22**

## 2.1 Completed and merged

### Evidence / architecture
- Gate 0 evidence lock and architecture baseline
- immutable reconnaissance evidence and checksums
- `docs/MASTER_SPEC.md`
- Coder A and Coder B playbooks

### Crawler lane
- CRAWL-001 - Python crawler foundation
- CRAWL-002 - SQLite migration runner
- CRAWL-003 - crawl runs, URL registry, discovery provenance
- CRAWL-004 - conservative URL normalization

### Frontend lane
- WEB-001 - Next.js frontend foundation
- WEB-001A - Next.js 16 baseline
- WEB-002 - public route shells
- WEB-003 - `ContentRepository` contract
- WEB-003A - relationship/filter consistency correction

### Shared contract lane
- CONTRACT-001 - shared JSON Schema common foundation

## 2.2 Current gate

**Gate 3 - Complete public discovery inventory: CLOSED / PASS**
**Gate 4 - Content contracts and route-specific extraction: AUTHORIZED**

Gate 3 full discovery reached full queue exhaustion, passed all 9 mechanical validator checks, received human owner review approval on 2026-09-26, and was formally closed and evidence-frozen via ARCH-012 (PR #57 merged as `39ea479a99c8d4b1eb0df85500ca2ce0a8f103e7`).

Current active architecture ticket:
- ARCH-013 - Lock content fidelity, first-class mobile, and official ERP invariants.

## 2.3 Current transition

**Gate 4 - CONTRACT IMPLEMENTATION SEQUENCE**

Next sequential implementation tickets authorized after ARCH-013:
1. CONTRACT-002 - evidence-backed core entity schemas (Department, Program, Faculty, News, Notice);
2. CONTRACT-003 - normalized snapshot envelope/versioning;
3. CRAWL-018 - extractor framework;
4. Route-specific extractors (CRAWL-019+);
5. MOB-003 - mobile contract adapter (fixture alignment; must not race shared contracts).

---

# 3. Project control model

```text
PROJECT OWNER
    |
    +--> HIGH-REASONING ARCHITECT / REVIEWER
    |       owns architecture decisions
    |       writes deterministic tickets
    |       reviews every PR before merge
    |       closes gates
    |
    +--> CODER A / OpenCode
    |       crawler, discovery, extraction, normalization, parity
    |       default ownership: services/crawler/**
    |
    +--> CODER B / Gemini
            frontend, design system, routes, components, accessibility UI
            default ownership: apps/web/** and later packages/ui/**
```

Shared paths are never edited casually.

`packages/contracts/**` may be changed only through a dedicated `CONTRACT-*` ticket.

Platform paths such as `.github/**` require an explicit platform/CI ticket.

---

# 4. Non-negotiable development rules

1. One ticket per branch.
2. One ticket per PR unless the architect explicitly groups work.
3. Workers never merge their own PR.
4. Every worker branches from the current reviewed `main`.
5. Workers do not start the next ticket automatically.
6. A worker stops if it needs a forbidden path.
7. A worker stops if the repository disagrees with architecture docs.
8. A worker stops on security/private-data concerns.
9. A worker does not add dependencies unless the ticket explicitly permits them.
10. A worker does not reinterpret architecture.
11. Protected systems remain out of scope unless BIT explicitly authorizes integration.
12. No LLM rewrites official institutional content during ingestion.
13. Every imported fact must remain traceable to source evidence.
14. No gate is complete because code merely "looks good."
15. Gate closure requires explicit exit-criteria review.
16. **Lossless public-content fidelity invariant**: The target is complete in-scope public-content parity. Ingestion, normalization, rendering, and mobile adaptation must observe explicit rules for no silent shortening, summarization, simplification, omission, or AI rewriting of official BIT public content. Visual and UX modernization (hierarchy, cards, typography, animation, navigation, search, accessibility) is permitted only when content completeness, semantics, accessibility, and provenance remain intact. Presentation changes must never alter factual meaning or remove text. Provenance and source representation must be sufficient to audit exact completeness. Any editorial rewrite/removal must be an explicit human-reviewed migration decision, never an ingestion default. Broken/template/protected/external content is quarantined per migration disposition, not silently lost. Documents/links remain first-class. Parity must be measurable, not assumed.
17. **First-class mobile application invariant**: The Expo + React Native mobile application is a core pitch and deliverable (mobile first-class), sharing the same normalized source of truth, not a wrapper, web view, or secondary demo. It consumes the exact same normalized content contracts and source of truth as the web application. No independent mobile crawler; no manually duplicated institutional facts; no legacy-site WebView as primary architecture. Public-content coverage must track complete web parity unless an explicit mobile-form-factor exception is reviewed and approved.
18. **Official ERP primary authenticated student destination invariant**: Official destination URL is `https://erpportal.bitmesra.ac.in/`. Both web and mobile UIs must provide a prominent "Student Login / ERP" entry point as an external handoff/deep-link to the official portal. Strictly no fake login / login imitation, NO credential collection/storage/proxying, NO authenticated ERP scraping, and NO authenticated WebView as a pseudo-native login. ERP remains protected/external for crawler and content purposes while being prominently accessible in the product UI. Future API/SSO integration requires Gate-10+ technical discovery and formal BIT authorization.

---

# 5. Mandatory worker context reset

Every new ticket starts with:

```text
CONTEXT RESET - MANDATORY

You have no authority to rely on memory from previous chats.

Before doing anything:
1. Read docs/MASTER_SPEC.md.
2. Read your own worker playbook.
3. Read the current ticket.
4. Inspect only files needed for the ticket.
5. State allowed and forbidden paths before editing.
6. Do not reinterpret architecture.
7. Do not proceed to another ticket after completing this one.
8. If repository state conflicts with the documents, stop and report it.

Repository documents are the source of truth, not conversational memory.
```

---

# 6. Gate lifecycle

Every gate follows the same control cycle.

```text
ENTRY REVIEW
    |
    v
approved prerequisites exist
    |
    v
tickets assigned
    |
    +--> worker A lane
    |
    +--> worker B lane
    |
    +--> shared/platform tickets when explicitly authorized
    |
    v
PR-by-PR architecture review
    |
    v
all gate work merged
    |
    v
GATE EXIT AUDIT
    |
    +--> tests
    +--> scope boundaries
    +--> evidence/provenance
    +--> security
    +--> unresolved blockers
    +--> required artifacts
    |
    v
PASS -> next gate
FAIL -> corrective ticket(s), remain in same gate
```

No worker decides that a gate is complete.

---

# 7. Gate 0 - Evidence lock and project charter

Status: **COMPLETE**

## Objective

Freeze source evidence, project scope, safety boundaries, and implementation authority before production code.

## Required outputs

- five reconnaissance inputs copied into immutable evidence folder;
- checksum manifest;
- formal master spec;
- worker playbooks;
- public-only scope;
- protected-system exclusions;
- branch/PR policy.

## Exit criteria

- hashes match documented values;
- evidence files are not edited in place;
- project owner accepts public-only boundary;
- initial architecture is committed.

## Re-entry trigger

Gate 0 is reopened only if:

- source evidence is discovered to be corrupt;
- original reconnaissance inputs were incomplete or mislabeled;
- project scope changes materially.

New evidence receives a new immutable snapshot rather than replacing the old evidence.

---

# 8. Gate 1 - Repository foundation and contracts

Status: **PASS - CLOSED 2026-09-22**

## Objective

Create stable implementation foundations before crawler networking, fixture-driven UI expansion, or production-like behavior.

## Crawler work

Completed:
- CRAWL-001 - Python skeleton
- CRAWL-002 - deterministic migration system
- CRAWL-003 - durable URL/discovery registry
- CRAWL-004 - conservative URL normalization

## Frontend work

Completed:
- WEB-001 - Next.js skeleton
- WEB-001A - supported Next.js 16 baseline
- WEB-002 - public route shells
- WEB-003 - `ContentRepository`
- WEB-003A - contract relationship consistency

## Shared contract work

Completed:
- CONTRACT-001 - shared JSON Schema common foundation

### CONTRACT-001 required minimum

- `packages/contracts/**`
- JSON Schema Draft 2020-12
- common definitions for:
  - verification state
  - content status
  - source provenance
  - base entity
- deterministic manifest
- dependency-free structural validator

Do **not** freeze all final entity schemas yet.

Those become evidence-backed in Gate 4.

## Gate 1 exit audit

Must verify:

- crawler lint passes;
- crawler tests pass;
- frontend lint passes;
- frontend typecheck passes;
- frontend tests pass;
- frontend production build passes;
- shared JSON Schema package exists;
- no worker crossed ownership boundaries;
- no networking was introduced accidentally;
- no real institutional facts were hard-coded into the route shells;
- current `main` is coherent after all merged PRs.

### Gate 1 audit result

**PASS**

The formal Gate 1 exit criteria are satisfied:
- Python lint/tests were reported green on the reviewed crawler work;
- frontend lint/build were reported green, with typecheck/tests also passing;
- the shared JSON Schema package exists on `main`;
- reviewed changed-file scopes show no crawler/frontend ownership crossover.

Process caveat: independent GitHub-hosted CI was not yet present during Gate 1. This does not contradict the formal Gate 1 exit criteria, but it is an enterprise-process gap. INFRA-001 is therefore an early Gate 2 priority.

Gate 1 is closed.

---

# 9. Gate 2 - Deterministic discovery crawler and frontend shell system

Status: **PLANNED**

## Objective

Build a safe, resumable discovery engine and a reusable frontend shell/design system without yet claiming content parity.

## Entry requirements

- Gate 1 PASS;
- contracts foundation merged;
- current `main` clean;
- worker branches created from the Gate 1 closure commit.

## Crawler ticket sequence

- CRAWL-005 - sitemap parser
- CRAWL-006 - recon seed importer
- CRAWL-007 - scope policy
- CRAWL-008 - robots policy
- CRAWL-009 - HTTP fetcher
- CRAWL-010 - snapshot store
- CRAWL-011 - HTML link extractor
- CRAWL-012 - link graph persistence
- CRAWL-013 - scheduler/resume
- CRAWL-014 - classification registry
- CRAWL-015 - discovery reports
- CRAWL-016 - controlled live smoke crawl CLI

CRAWL-004 already provides URL identity normalization and is a dependency of seed import and future crawl discovery.

## Frontend ticket sequence

- WEB-004 - synthetic fixture repository
- WEB-005 - design tokens
- WEB-006 - global layout
- WEB-007 - desktop navigation
- WEB-008 - mobile navigation
- WEB-009 - entity layout primitives
- WEB-010 - review-mode shell

## Recommended platform ticket

- INFRA-001 - baseline GitHub Actions checks for crawler, web, and contracts

This should be added early in Gate 2 so later PRs are independently verified by GitHub rather than relying only on worker-local test reports.

## Safety defaults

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

## Gate 2 exit criteria

- crawler unit suite green;
- default mode makes no live requests;
- live mode requires explicit `--live`;
- 0.5 req/s default;
- concurrency 1 default;
- GET/HEAD only;
- no auth/form submission;
- local fixture crawl deterministic;
- controlled 50-URL live smoke crawl can start, pause, resume, and stop safely;
- frontend shell/navigation works with synthetic fixture content only;
- accessibility basics preserved;
- CI runs automatically on PRs if INFRA-001 is accepted.

---

# 10. Gate 3 - Complete public discovery inventory

Status: **PLANNED**

## Objective

Measure the actual public information estate before freezing extraction rules or claiming completeness.

## Entry requirements

- Gate 2 PASS;
- controlled live crawl behavior reviewed;
- crawl configuration recorded;
- robots policy tested;
- no unresolved safety blocker.

## Crawler work

- CRAWL-017 - full discovery command
- complete seed union:
  - official sitemap
  - homepage/manual seed
  - normalized destinations from recon outlink graph
  - crawler-discovered links
  - redirect destinations
  - approved manual review seeds
- resume until each candidate is:
  - exhausted;
  - excluded;
  - review-required;
  - failed terminally with reason.

## Discovery policy

- public HTML: fetch and parse;
- PDFs/docs/spreadsheets/presentations: register, body deferred;
- images: register, do not bulk fetch;
- CSS/fonts: ignore content-wise;
- JavaScript: record when linked; do not execute initially;
- external links: register, do not recursively crawl;
- login/protected services: record as protected/external; do not crawl.

## Frontend work

Fixture-based route/template exploration may continue only with synthetic content.

No claim of real content parity is allowed yet.

## Required reports

- discovered URL inventory;
- status report;
- route-family inventory;
- document inventory;
- asset inventory;
- external-host inventory;
- protected-service inventory;
- malformed/review queue;
- template-junk-candidate report;
- crawl failures;
- unfetched candidates;
- provenance completeness.

## Gate 3 exit criteria

- crawl queue reaches stable terminal states;
- every stored URL has provenance;
- every internal candidate has a classification;
- route-family inventory exists;
- failure report exists;
- no protected/private content was crawled;
- unresolved anomalies are explicit.

## Evidence freeze point

At Gate 3 exit, the following may finally be frozen:

- route-family taxonomy;
- representative raw HTML fixtures;
- selector evidence;
- known document/link patterns;
- high-frequency malformed patterns;
- route-specific extraction priorities.

Before Gate 3, these must remain provisional.

---

# 11. Gate 4 - Content contracts and route-specific extraction

Status: **PLANNED**

## Objective

Convert captured public source pages into typed, source-traceable normalized entities.

## Contract work

Proposed future dedicated shared tickets:

- CONTRACT-002 - evidence-backed core entity schemas
- CONTRACT-003 - normalized snapshot envelope/versioning

These tickets are **TO BE FROZEN FROM GATE 3 EVIDENCE**.

Do not finalize them earlier.

## Crawler sequence

- CRAWL-018 - extractor framework
- CRAWL-019 - generic page extractor
- CRAWL-020 - department extractor
- CRAWL-021 - faculty/profile extractor
- CRAWL-022 - notice/update extractor
- CRAWL-023 - program/course extractor
- CRAWL-024 - event/news/achievement/publication extractors

Additional extractors may be introduced only from reviewed Gate 3 evidence.

## Extraction rules

Every normalized record must include provenance.

Official source text may be cleaned structurally but not rewritten by an LLM.

The extractor stores:

- source URL;
- snapshot ID/hash;
- extraction time;
- extractor ID/version;
- confidence/review state;
- normalized fields;
- preserved source fragment/text where appropriate.

## Frontend work

Gemini builds fixture-driven entity templates matching the reviewed contracts.

No template reads crawler internals directly.

All content access remains behind `ContentRepository`.

### Contract acceptance requirements:
- Contracts must provide comprehensive fields, structures, and provenance metadata sufficient to represent complete official content, body text, metadata, and outbound documents/links without forcing summaries, truncation, or information loss.
- Summary-only representations are strictly prohibited for full entity copy; schemas must accommodate complete source copy while allowing clean presentation layers. (Normative requirements only; CONTRACT-002 defines schemas).

## Gate 4 exit criteria

- core entities have shared JSON Schema;
- TypeScript/Python models align with schemas;
- contracts support complete content and provenance representation without forcing summaries or truncation;
- representative route fixtures pass;
- provenance required everywhere;
- extractor confidence and review status stored;
- no LLM rewriting of facts;
- route-family coverage is measured.

---

# 12. Gate 5 - Information architecture and migration mapping

Status: **PLANNED**

## Objective

Map every discovered legacy page to an explicit future action.

## Required migration dispositions

Every in-scope legacy page must receive one of:

- `MIGRATE`
- `REDIRECT`
- `ARCHIVE`
- `EXTERNAL_SERVICE`
- `BROKEN_LEGACY`
- `REVIEW`

No silent dropping.

## Proposed shared contract ticket

- CONTRACT-004 - migration ledger schema

TO BE FROZEN FROM GATE 3/4 EVIDENCE.

## Outputs

- top-level navigation;
- audience navigation;
- clean route scheme;
- legacy URL -> target/action ledger;
- duplicate candidate groups;
- archive policy;
- review queue;
- document routing policy;
- external-service mapping.

## Frontend work

Navigation and route rendering is aligned to the approved IA.

## Gate 5 exit criteria

- every discovered legacy page has a disposition;
- uncertain decisions remain `REVIEW`;
- deletion is never inferred on BIT's behalf;
- redirect map is machine-readable;
- IA is documented and traceable to public-content inventory.

---

# 13. Gate 6 - Content parity alpha

Status: **PLANNED**

## Objective

Render the real normalized snapshot through the modern frontend.

## Crawler work

- CRAWL-025 - normalized snapshot exporter
- CRAWL-026 - migration parity report

## Frontend work

- WEB-020 - snapshot adapter
- entity templates render normalized data;
- review mode;
- filters;
- search shell;
- migration dashboard integration.

## Required prototype trust features

### Review Mode

For any rendered content, show:

- source URL;
- source snapshot;
- source SHA-256;
- extractor ID/version;
- verification state;
- legacy URL;
- migration disposition;
- new route;
- warnings/review flags.

### Migration Dashboard

Show measurable counts:

- discovered;
- fetched;
- documents;
- external;
- template-junk candidates;
- broken;
- normalized;
- mapped;
- unresolved.

## Gate 6 exit criteria

- every normalized entity can render;
- no hard-coded institutional facts in React;
- all rendered facts trace to public source evidence;
- internal links resolve;
- unresolved migration count is visible;
- parity report is reproducible;
- content parity acceptance explicitly verifies:
  * no missing in-scope source pages or entities;
  * no silent text truncation, shortening, or summary substitution;
  * documents and outbound source links preserved;
  * web and mobile normalized-content parity;
  * all discrepancies become explicit review items in the migration dashboard.

---

# 14. Gate 7 - Search, UX, accessibility, SEO, and performance

Status: **PLANNED**

## Objective

Turn content parity into a high-quality public experience.

## Frontend sequence

- WEB-019 - search shell/provider integration as approved
- WEB-021 - metadata/canonical generation
- WEB-022 - sitemap/robots for new site
- WEB-023 - accessibility test suite
- WEB-024 - Playwright end-to-end suite
- WEB-025 - performance review/budgets

Earlier navigation/design tickets continue to mature here.

## Accessibility

Target: **WCAG 2.2 AA**.

Required:

- keyboard navigation;
- visible focus;
- semantic landmarks/headings;
- accessible menus;
- skip links;
- form labels where forms exist;
- color contrast;
- reduced-motion respect when animation exists;
- automated axe checks plus manual keyboard review.

## SEO

Required:

- unique titles;
- unique descriptions where appropriate;
- canonical URLs;
- generated sitemap;
- machine-readable redirects;
- structured internal linking;
- no homepage-wide canonical bug.

## Performance

Measure:

- server/client JS balance;
- route payload;
- image behavior;
- web-vitals-oriented budgets;
- caching policy;
- search/index cost.

## Gate 7 exit criteria

- accessibility checks meet agreed thresholds;
- keyboard review passes;
- unique metadata/canonical behavior;
- sitemap generated;
- redirects derived from migration ledger;
- search indexes normalized entities;
- performance budgets measured and documented.

---

# 15. Gate 8 - QA, security, resilience, and release candidate

Status: **PLANNED**

## Objective

Produce a releasable unofficial prototype with explicit security, quality, and resilience evidence.

## Security baseline

Use established secure-development practice as a review reference.

Recommended references:

- NIST Secure Software Development Framework (SSDF);
- OWASP Application Security Verification Standard (ASVS), current stable release;
- dependency, secret, and supply-chain scanning.

Prototype scope remains public-content only, so authenticated application controls are not fabricated merely to satisfy checklists.

## Required workstreams

- unit tests;
- integration tests;
- contract tests;
- e2e tests;
- dependency scan;
- secret scan;
- provenance audit;
- broken-link report;
- content parity review;
- unknown route-family review;
- failure-mode testing;
- backup/export reproducibility;
- preview release checklist;
- prototype banner/disclaimer verification.

## Gate 8 exit criteria

- all relevant test suites green;
- no secret/private source data in repository;
- dependency/secret scanning green or documented;
- broken-link report reviewed;
- parity report reviewed;
- zero unknown in-scope route families without explicit review state;
- unofficial-prototype banner present;
- release candidate can be reproduced from documented steps.

---

# 16. Gate 9 - Demo release

Status: **PLANNED**

## Objective

Deploy a polished, traceable prototype that can be shown to the BIT Webmaster/ICT/admin team without developer tools.

## Required outputs

- preview deployment;
- migration dashboard;
- source review mode;
- architecture MD/PDF;
- 5-minute demo script;
- known limitations;
- rollback/deploy notes;
- public-content parity summary;
- clear unofficial-prototype disclaimer.

## Demo acceptance

The project owner must be able to:

- open the site from a normal browser;
- navigate key public sections;
- demonstrate migrated public content;
- show provenance for any displayed fact;
- show unresolved/review counts;
- explain protected systems remain external;
- show that migration decisions are measurable, not hidden.

## Cost objective

Prototype/demo hosting should remain as close to free as reasonably possible, while still being a real deployable site.

---

# 17. Gate 10 - Authorized BIT technical discovery

Status: **FUTURE - REQUIRES BIT INTEREST/AUTHORIZATION**

No production integration work begins before this gate.

## Request from BIT

- official source repository access;
- staging environment;
- current CMS/editor workflow;
- public-content database/API information;
- hosting topology;
- DNS/SSL ownership;
- deployment process;
- roles and approvals;
- backup/restore process;
- accessibility/security policy;
- analytics requirements;
- legal/privacy requirements;
- SSO/integration constraints.

## Rules

- no production changes;
- no credential collection in prototype channels;
- no crawling behind login;
- no assumptions that current CMS/database resembles the prototype;
- technical discovery is documented before integration design.

---

# 18. Gate 11 - Production integration pilot

Status: **FUTURE - AUTHORIZED ONLY**

## Objective

Replace prototype snapshot-only data access with an approved production integration.

## Architecture direction

Prefer:

```text
Frontend
   |
ContentRepository
   |
approved CMS/API adapter
   |
BIT-controlled systems
```

Avoid browser scraping for normal production content delivery when an official CMS/API is available.

## Required capabilities

- staging;
- RBAC;
- audit trail;
- editorial approval workflow;
- secrets management;
- production-grade storage;
- monitoring/logging;
- backup;
- rollback;
- controlled content synchronization;
- approved SSO/API integration where required.

## Security

Production verification should map relevant requirements to NIST SSDF and OWASP ASVS, adapted to the actual system surface.

---

# 19. Gate 12 - Production cutover

Status: **FUTURE - AUTHORIZED ONLY**

## Required cutover plan

- named BIT owners;
- final content freeze window;
- validated redirect map;
- DNS plan;
- SSL/TLS plan;
- backup confirmation;
- database/content export;
- rollback point;
- staging sign-off;
- accessibility sign-off;
- security sign-off;
- smoke tests;
- monitoring;
- incident contact path;
- post-cutover observation window.

No DNS or production data changes without explicit authorization.

---

# 20. Gate 13 - Operations

Status: **FUTURE**

## Recurring operations

- dependency updates;
- uptime monitoring;
- error monitoring;
- scheduled accessibility checks;
- link-integrity checks;
- content quality reports;
- backup verification;
- restore drills;
- security patching;
- audit-log review;
- performance trend review;
- stale-content review;
- periodic redirect validation;
- certificate/DNS ownership review;
- disaster recovery exercises.

Operational ownership belongs to the authorized production team, not the prototype alone.

---

# 21. Master crawler ticket DAG

```text
CRAWL-001 Python skeleton
   |
CRAWL-002 migrations
   |
CRAWL-003 URL registry
   |
CRAWL-004 URL normalization
   |
   +--> CRAWL-005 sitemap parser
   |
   +--> CRAWL-006 recon seed importer
   |
   +--> CRAWL-007 scope policy
            |
        CRAWL-008 robots policy
            |
        CRAWL-009 HTTP fetcher
            |
        CRAWL-010 snapshot store
            |
        CRAWL-011 HTML link extractor
            |
        CRAWL-012 link graph persistence
            |
        CRAWL-013 scheduler/resume
            |
        CRAWL-014 classification registry
            |
        CRAWL-015 discovery reports
            |
        CRAWL-016 live smoke CLI
            |
        CRAWL-017 full discovery
            |
        [Gate 3 evidence freeze]
            |
        CRAWL-018 extractor framework
            |
        CRAWL-019 generic extractor
            |
        +--> CRAWL-020 department
        +--> CRAWL-021 faculty/profile
        +--> CRAWL-022 notice/update
        +--> CRAWL-023 program/course
        +--> CRAWL-024 event/news/etc.
            |
        CRAWL-025 snapshot exporter
            |
        CRAWL-026 parity report
```

Some route-specific extractors may run in parallel **after** the extractor framework and reviewed Gate 3 evidence exist.

---

# 22. Master frontend ticket DAG

```text
WEB-001 foundation
   |
WEB-001A Next.js 16 baseline
   |
WEB-002 route shells
   |
WEB-003 ContentRepository
   |
WEB-003A relationship consistency
   |
WEB-004 fixture repository
   |
WEB-005 design tokens
   |
WEB-006 global layout
   |
   +--> WEB-007 desktop nav
   +--> WEB-008 mobile nav
   |
WEB-009 entity layout primitives
   |
WEB-010 review-mode shell
   |
WEB-011 homepage structure
   |
   +--> WEB-012 department template
   +--> WEB-013 program template
   +--> WEB-014 person/faculty template
   +--> WEB-015 notice list/detail
   +--> WEB-016 event/news
   +--> WEB-017 campus
   +--> WEB-018 directory
   +--> WEB-019 search shell
   |
WEB-020 snapshot adapter
   |
WEB-021 metadata/canonical
   |
WEB-022 sitemap/robots
   |
WEB-023 accessibility tests
   |
WEB-024 Playwright
   |
WEB-025 performance review
```

Template tickets may run in limited parallel only if they do not overlap files or shared layout contracts.

---

# 23. Shared contract roadmap

## Mobile ticket sequence

The Expo + React Native mobile application is a first-class deliverable (mobile first-class) sharing the exact same normalized source of truth and content contracts as the web application. Mobile implementation DAG remains MOB-003..008 in Gate 4 (no mobile implementation in ARCH-013).

Mobile and web planning must incorporate a prominent external entry point to the official BIT ERP portal (`https://erpportal.bitmesra.ac.in/`). ERP is an external handoff/deep-link only; no fake login forms, credential collection, authenticated WebView, or auth scraping, without moving private authentication into prototype scope.

### MOB-001 - Expo foundation

Create `apps/mobile` with Expo, React Native, strict TypeScript, linting,
typecheck, tests, deterministic configuration, and a development baseline that
can run without production credentials.

### MOB-002 - navigation shell

Add Expo Router public navigation, accessible screen structure, loading/error
boundaries, and fixture-only top-level route shells.

### MOB-003 - shared-content fixture adapter

Create a mobile repository/adapter boundary aligned to reviewed contracts.
Synthetic fixtures only until Gate 4 contracts freeze.

### MOB-004..008 - fixture-driven public surfaces

Implement mobile home, academics/programmes/departments, public people,
notices/events/news/documents, research/campuses/admissions/placements/contacts.
No duplicated hard-coded institutional facts.

### MOB-009 - search/deep-link/offline states

Add public search UX, safe deep-link routing, connectivity-aware loading/error
states, and bounded public-content caching without credentials.

### MOB-010 - normalized snapshot adapter

Consume the same versioned normalized snapshot/public API contract as the web
application and add web/mobile parity tests.

### MOB-011 - mobile quality hardening

Accessibility, performance, dependency/security review, crash-safe error
handling, privacy review, and automated checks.

### MOB-012 - testable Android release candidate

Validate Expo Go where compatible and create a development/release Android
build suitable for project-owner testing. App-store publication remains outside
the pre-authorization demo scope and requires the relevant store ownership and
credentials.

## CONTRACT-001 - Gate 1 common schema foundation

Status: **COMPLETE / MERGED**

Defines only stable common primitives.

## CONTRACT-002 - Gate 4 core entity schemas

Status: future.

Must be derived from Gate 3 discovery evidence.

Expected classes include reviewed versions of:

- Campus;
- Department;
- Program;
- Person;
- Notice;
- Event;
- Document;
- GenericPage;
- other evidence-backed entities.

Fields are not frozen until evidence is reviewed.

## CONTRACT-003 - normalized snapshot envelope

Status: future.

Defines:

- snapshot version;
- schema version;
- generation metadata;
- entity collections;
- provenance requirements;
- compatibility policy.

## CONTRACT-004 - migration ledger schema

Status: future.

Defines machine-readable legacy URL disposition records.

All shared contract tickets require dedicated branches and cannot be casually modified from worker feature branches.

---

# 24. Platform / CI roadmap

These are project-level tasks, not worker improvisations.

## INFRA-001 - baseline GitHub Actions

Recommended near Gate 2 start.

Jobs:

- crawler: install, Ruff, pytest;
- web: frozen install, lint, typecheck, test, build;
- contracts: schema structural validation.

## INFRA-002 - PR protection policy

When repository permissions allow:

- require PR;
- block direct main pushes;
- require successful CI;
- require current branch before merge where appropriate;
- prevent force-push to main.

## INFRA-003 - preview deployment

Add preview deployment only after frontend has enough fixture-driven shell to be meaningful.

## SECURITY-001 - dependency/secret scanning

Required no later than Gate 8; can be introduced earlier.

## RELEASE-001 - reproducible demo deployment

Gate 9.

---

# 25. Parallelization matrix

| Stage | OpenCode / Coder A | Gemini / Coder B | Mobile lane | Shared |
|---|---|---|---|---|
| Gate 1 | CRAWL-001..004 | WEB-001..003A | not started | CONTRACT-001 |
| Gate 2 | CRAWL-005..016 | WEB-004..010 | not started | INFRA-001 recommended |
| Gate 3 | CRAWL-017 + reports | fixture templates | MOB-001/002 synthetic shell | none unless evidence demands |
| Gate 4 | CRAWL-018..024 | WEB-011..018 | MOB-003..008 | CONTRACT-002/003 |
| Gate 5 | mapping tooling | navigation/route alignment | route/deep-link alignment | CONTRACT-004 |
| Gate 6 | CRAWL-025..026 | WEB-019/020 + review UI | MOB-009/010 parity integration | parity integration |
| Gate 7 | data QA/search support | WEB-021..025 | MOB-011 quality hardening | SEO/a11y/perf policies |
| Gate 8 | crawler/data regression | e2e/security-facing UI | MOB-011 release QA | SECURITY/CI |
| Gate 9 | snapshot/parity support | deployed demo UI | MOB-012 Android/Expo release candidate | release docs |
| Gate 10+ | only by authorization | only by authorization | only by authorization | BIT technical ownership |

Workers may run simultaneously only if allowed paths do not overlap.

---

# 26. PR review protocol

Every PR review checks five dimensions.

## 26.1 Scope

- ticket only;
- allowed paths only;
- no hidden extra feature;
- no unapproved dependency;
- no architecture drift.

## 26.2 Correctness

- implementation matches ticket;
- edge cases covered;
- no obvious data-loss behavior;
- deterministic behavior where required.

## 26.3 Safety

- no private/authenticated crawling;
- no credentials;
- no form submission;
- no unsafe default network behavior;
- no source evidence destruction.

## 26.4 Tests

- ticket-required tests;
- prior tests remain green;
- lint/typecheck/build where relevant;
- CI green once CI exists.

## 26.5 Architecture

- boundaries preserved;
- contracts respected;
- provenance preserved;
- no direct frontend dependence on crawler internals;
- no worker-owned path violations.

Merge occurs only after review PASS.

---

# 27. Branch naming

Crawler:

```text
crawler/CRAWL-###-short-name
```

Frontend:

```text
web/WEB-###-short-name
```

Contracts:

```text
contracts/CONTRACT-###-short-name
```

Platform:

```text
infra/INFRA-###-short-name
security/SECURITY-###-short-name
release/RELEASE-###-short-name
docs/DOCS-###-short-name
```

---

# 28. Required ticket anatomy

Every implementation ticket must contain:

```text
TASK ID
TITLE
OBJECTIVE
WHY TASK EXISTS
PREREQUISITES
FILES ALLOWED
FILES FORBIDDEN
INPUT
OUTPUT
RULES
EDGE CASES
TESTS
ACCEPTANCE CRITERIA
VERIFY COMMANDS
WHAT TO RETURN
STOP CONDITIONS
```

Low-reasoning workers implement exact tickets.

They do not receive broad instructions such as "make it enterprise grade."

---

# 29. Stop conditions

A worker must stop when:

- prerequisite is missing;
- repository differs from architecture docs;
- forbidden path is required;
- dependency is needed but not approved;
- ticket is ambiguous in a way that changes architecture;
- existing tests fail before its changes;
- private/authenticated data is encountered;
- a network safety control would need to be bypassed;
- a shared contract mismatch is discovered;
- implementation would require inventing institutional facts;
- production credentials or production-system access appears necessary.

Stopping is a correct outcome.

A blocker is resolved by a dedicated corrective/contract/architecture ticket.

---

# 30. Source evidence and provenance rules

Each imported content item must retain:

- source URL;
- fetched/snapshot timestamp;
- source body SHA-256;
- extractor ID;
- extractor version;
- legacy URL;
- extraction/migration status;
- verification state.

Source evidence is immutable.

Normalization creates derived records; it never destroys the original evidence.

---

# 31. URL migration rules

Each discovered legacy page URL must ultimately receive one explicit disposition.

```text
MIGRATE
REDIRECT
ARCHIVE
EXTERNAL_SERVICE
BROKEN_LEGACY
REVIEW
```

No implicit deletion.

No "probably unused, so remove it."

Uncertain content stays `REVIEW`.

---

# 32. Crawler state model

Core state progression:

```text
DISCOVERED
    ->
PENDING
    ->
QUEUED
    ->
FETCHING
    ->
FETCHED
```

Failure branches:

```text
FETCHING
    ->
FAILED_RETRYABLE
    ->
QUEUED
```

or

```text
FETCHING
    ->
REVIEW_REQUIRED / FAILED_TERMINAL / EXCLUDED
```

Exact persisted state enum follows the reviewed registry contract.

Resume must not duplicate successfully completed work.

---

# 33. Robots/error policy

Robots retrieval:

- 200 -> parse and obey;
- 404/410 -> record absent and continue under approved public-only policy;
- 401/403 -> stop host and review;
- 429 -> stop/back off;
- 5xx -> stop host and human review;
- network failure after retries -> review.

A robots failure never means unrestricted crawling.

---

# 34. Protected-system boundary

The prototype may link to protected services, but does not copy or crawl them.

### Official ERP Portal Invariant
- **Official URL:** `https://erpportal.bitmesra.ac.in/`
- The official ERP portal is the primary authenticated student destination.
- **Architectural distinction:** ERP remains protected/external for crawler and content-migration purposes, while being intentionally prominent in the product UI (both web and mobile) as an external authenticated destination.
- **Prominent external-entry rule:** Web primary navigation, home surfaces, and student-service surfaces, as well as mobile navigation drawers and tabs, must expose a prominent "Student Login / ERP" entry point.
- **Handoff rule:** Opening ERP is strictly an external handoff or deep-link to `https://erpportal.bitmesra.ac.in/` in the system browser or handler.
- **Strict prohibitions:**
  - strictly no fake login / login imitation;
  - strictly no credential collection (do not collect, store, or proxy ERP credentials);
  - strictly no authenticated ERP scraping;
  - strictly no authenticated WebView as a pseudo-native login;
  - strictly NO implying SSO exists unless BIT explicitly authorizes and provides it.
- Other public sections remain fully visible; ERP does not replace public content or navigation.

Examples of protected/external systems:
- ERP (`https://erpportal.bitmesra.ac.in/`);
- student login;
- staff login;
- grades;
- attendance;
- fees;
- private admissions systems;
- private placement systems;
- employee systems;
- webmail;
- systems requiring credentials.

Future integration requires explicit authorization, documented APIs/SSO, staging, and security review.

---

# 35. Frontend content rule

React pages/components do not hard-code institutional facts.

Visual and UX modernization (layout hierarchy, cards, typography, animations, responsive design, search, accessibility) is permitted only when content completeness, factual meaning, semantics, accessibility, and source provenance remain intact. Presentation changes must never alter factual meaning or remove text.

Primary navigation, home surfaces, and student-service surfaces may surface "Student Login / ERP" prominently as an external link/handoff to the official portal (`https://erpportal.bitmesra.ac.in/`). ERP is easily accessible without replacing public content or navigation. Strictly no fake login / login imitation, no credential collection/storage/proxying, no authenticated ERP scraping, and no authenticated WebView.

Prototype content progression:

```text
route shells
    ->
synthetic fixture repository
    ->
normalized snapshot adapter
    ->
future authorized CMS/API adapter
```

The `ContentRepository` boundary exists so the presentation layer does not care where content comes from.

---

# 36. Review Mode and migration dashboard

These are mandatory trust features, not optional developer tools.

## Review Mode

Designed for project owner/BIT reviewer verification.

It should make source traceability visible without opening developer tooling.

## Migration dashboard

Must expose completion and unresolved counts.

The dashboard is part of the proof that content was not silently omitted.

---

# 37. Demo truth standard

Do not claim:

"every public BIT item has been migrated"

until Gate 3 inventory is complete and later parity reporting supports that statement.

Allowed wording before then:

"the target is complete in-scope public-content parity, and completeness is measured through the discovery and migration ledger."

At Gate 9, the demo should show **all discovered, in-scope, publicly accessible content at the selected snapshot date**, subject to explicit review/unresolved records.

---

# 38. Recovery and rollback procedures

## Bad worker branch

- do not merge;
- create correction on same branch when narrow;
- replace with new ticket/branch when architecture changed materially.

## Bad merged PR

- stop next tickets;
- identify exact regression;
- create dedicated corrective ticket;
- prefer forward fix if safe;
- use revert when the merged state is unsafe or blocks work.

## Broken migration

Applied migration files are immutable.

Never edit a historical applied migration to "fix" it.

Create a new numbered migration.

## Corrupt crawl run

- preserve raw run metadata;
- mark failed/review-required;
- start a new run;
- do not overwrite the failed run's evidence.

## Broken snapshot

- preserve the manifest and hash;
- generate a new version;
- never silently replace a released snapshot.

## Deployment failure

- keep prior preview/release deploy available where platform supports it;
- rollback to reviewed commit;
- record failure and corrective ticket.

---

# 39. Change-management policy

Architecture can evolve, but not silently.

Use an ADR or master-spec update when changing:

- major technology choice;
- content model semantics;
- repository ownership;
- security boundary;
- URL identity rules;
- provenance requirements;
- crawler safety behavior;
- migration dispositions;
- production integration strategy.

Small implementation details remain ticket-level unless they affect architecture.

---

# 40. Evidence-dependent freeze points

## Gate 3 freeze

Freeze from observed public site:

- route families;
- representative pages;
- selector evidence;
- content-pattern inventory;
- external/protected systems;
- malformed patterns.

## Gate 4 freeze

Freeze:

- evidence-backed entity schemas;
- extractor outputs;
- normalized snapshot contract.

## Gate 5 freeze

Freeze:

- information architecture;
- clean-route scheme;
- migration ledger;
- redirect strategy.

## Gate 10 freeze

Freeze only after BIT technical discovery:

- production adapter;
- CMS/API integration;
- deployment topology;
- RBAC;
- SSO;
- database;
- backup;
- DNS/SSL ownership;
- analytics;
- production monitoring.

---

# 41. Testing layers

## Crawler

- pure-function unit tests;
- database/migration tests;
- parser fixture tests;
- robots policy tests;
- mocked fetch tests;
- scheduler/resume tests;
- integration crawl fixtures;
- controlled live smoke only after safety gate.

## Frontend

- typecheck;
- unit tests;
- repository contract tests;
- component tests where useful;
- accessibility automated tests;
- Playwright e2e;
- production build.

## Contracts

- JSON parse;
- schema structural validation;
- schema compatibility tests;
- example payload validation once a validator is introduced.

## End-to-end

Later gates must verify:

- snapshot -> repository adapter -> page;
- source provenance -> review mode;
- legacy URL -> migration ledger -> new route;
- search -> normalized entity.

---

# 42. Enterprise security references

The project uses external standards as review references, not as excuses to add irrelevant complexity.

## NIST SSDF

Use for secure software lifecycle practices, especially:

- protecting development environments;
- secure development;
- vulnerability response;
- traceable build/release practice.

## OWASP ASVS

Use for relevant web application security verification controls.

Do not pretend the public prototype has authenticated business logic that does not exist.

## WCAG 2.2 AA

Use as the public-interface accessibility target.

Accessibility requires both automation and manual review.

---

# 43. Future production architecture principles

When authorized:

- prefer official APIs/CMS over scraping;
- maintain staging and production separation;
- use least-privilege RBAC;
- separate secrets from code;
- require audit logs for administrative actions;
- retain backups and tested restore;
- use monitoring and alerting;
- maintain redirect compatibility;
- document content approval;
- preserve accessibility and SEO during cutover;
- define named owners for operations.

Microservices are not a goal.

Clear boundaries, recoverability, auditability, and maintainability are the goal.

---

# 44. Current exact next actions

As of this document version:

1. Gate 3 is formally CLOSED / PASS (PR #57 merged as `39ea479a99c8d4b1eb0df85500ca2ce0a8f103e7`).
2. Gate 4 is the current authorized gate.
3. ARCH-013 locks owner-approved product invariants (lossless content fidelity, first-class mobile app, official ERP external destination).
4. Next execution sequence begins with CONTRACT-002 (evidence-backed core entity schemas: Department, Program, Faculty, News, Notice).
5. Follow with CONTRACT-003 (normalized snapshot envelope/versioning) and CRAWL-018 (extractor framework).
6. Route-specific extractors (CRAWL-019+) and mobile fixture adapter (MOB-003) follow sequentially. Real content work waits on reviewed Gate-4 contracts.
7. ERP UI entry is a planned prominent external handoff; do not implement fake login, credential collection, authenticated WebView, or auth scraping.
8. Do not claim CONTRACT-002, ERP UI, or real content integration is already implemented.

---

# 45. Gate status checklist

```text
Gate 0  Evidence lock and charter                 PASS
Gate 1  Repository foundation and contracts       PASS
Gate 2  Deterministic discovery crawler           PASS
Gate 3  Complete public discovery inventory       PASS
Gate 4  Content contracts and extraction          AUTHORIZED / IN PROGRESS
Gate 5  IA and migration mapping                  NOT STARTED
Gate 6  Content parity alpha                      NOT STARTED
Gate 7  Search/UX/a11y/SEO/performance            NOT STARTED
Gate 8  QA/security/release candidate             NOT STARTED
Gate 9  Demo release                              NOT STARTED
Gate 10 Authorized BIT discovery                  BLOCKED BY AUTHORIZATION
Gate 11 Production integration pilot              BLOCKED BY AUTHORIZATION
Gate 12 Production cutover                        BLOCKED BY AUTHORIZATION
Gate 13 Operations                                BLOCKED BY PRODUCTION
```

---

# 46. Completion definition for the project

The prototype work is not complete merely when the homepage looks modern.

The public modernization prototype reaches its intended demo milestone when:

- the public content estate has been measured;
- in-scope public content is normalized and traceable;
- every legacy page has an explicit migration disposition;
- normalized content renders in the modern site;
- unresolved items are visible rather than hidden;
- accessibility/SEO/performance are reviewed;
- QA/security checks pass;
- the site is deployed as an unofficial preview;
- the project owner can demonstrate content provenance and migration coverage without developer tools.

Production replacement is a separate authorized program beginning at Gate 10.

---

# 47. External standards references

- NIST SP 800-218, Secure Software Development Framework (SSDF) Version 1.1
- OWASP Application Security Verification Standard (ASVS), stable release
- W3C Web Content Accessibility Guidelines (WCAG) 2.2

These references complement the project-specific Master Spec. They do not override it.

---

# 48. Final operational rule

**Never skip a gate to make visible progress faster.**

The fastest path to a credible enterprise-grade demonstration is:

```text
evidence
-> deterministic foundations
-> safe discovery
-> measured inventory
-> typed extraction
-> explicit migration mapping
-> content parity
-> quality/security
-> deployable demo
-> authorized production discovery
```

Every shortcut that hides unresolved content, bypasses provenance, mixes worker ownership, or guesses production architecture creates rework later.

This document exists to prevent that.

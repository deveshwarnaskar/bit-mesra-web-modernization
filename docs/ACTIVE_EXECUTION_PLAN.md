# Active Execution Plan

**Status date:** 2026-09-26
**Project:** BIT Mesra Public Web Modernization  
**Authority:** Operational companion to `docs/MASTER_SPEC.md` and `docs/EXECUTION_BIBLE.md`  
**Owner:** deveshwarnaskar  
**Current gate:** Gate 3 — Complete public discovery inventory

> This file is a live execution ledger. It does not replace the Master Spec or Execution Bible. If this file conflicts with either, the higher-authority document wins.

## 1. Current verified state

### Repository / platform
- Gate 0 complete.
- Gate 1 PASS and closed.
- GitHub Actions baseline CI merged and active.
- Author identity guard active.
- Repository history author metadata was corrected on 2026-09-22.
- Current worker commits must use:
  - name: `deveshwarnaskar`
  - email: `deveshwarnaskar3@gmail.com`
- Workers must branch from current `main`; pre-history-rewrite feature branches must not be reused.

### Crawler lane
Completed and merged:
- CRAWL-001 — Python crawler foundation
- CRAWL-002 — SQLite migrations
- CRAWL-003 — URL/discovery registry
- CRAWL-004 — conservative URL normalization
- CRAWL-005 — deterministic sitemap parser
- CRAWL-006 — deterministic recon seed importer
- CRAWL-007 — scope policy
- CRAWL-008 — robots policy
- CRAWL-009 — safe HTTP fetcher
- CRAWL-010 — immutable content-addressed snapshot store
- CRAWL-010A — snapshot integrity hardening
- CRAWL-011 — deterministic HTML link extractor
- CRAWL-012 — link graph persistence
- CRAWL-013 — resumable scheduler/state machine
- CRAWL-014 — deterministic URL classification registry
- CRAWL-015 — deterministic discovery reports
- CRAWL-016 — controlled live smoke crawl CLI
- CRAWL-016A — same-invocation retry deferral and interrupt recovery hardening
- CRAWL-016B — smoke retry/resume regression coverage and documentation

Gate 2 crawler lane is complete. Gate 3 begins with CRAWL-017 full discovery.

### Frontend lane
Completed and merged:
- WEB-001 — frontend foundation
- WEB-001A — Next.js 16 baseline
- WEB-002 — route shells
- WEB-003 — ContentRepository contract
- WEB-003A — contract consistency
- WEB-004 — synthetic fixture repository
- WEB-005 — design tokens
- WEB-006 — global layout
- WEB-007 — desktop navigation
- WEB-008 — mobile navigation
- WEB-009 — entity layout primitives
- WEB-010 — review-mode shell

Gate 2 frontend lane is complete. Do not start WEB-011 before Gate 2 exit review.

### Mobile lane
Architecture extension approved by project owner:
- public mobile app will live under `apps/mobile/**`;
- Expo + React Native + strict TypeScript + Expo Router;
- web and mobile must share the same normalized public-content source of truth;
- no independent mobile crawler, private-system scraping, or duplicated
  institutional facts;
- MOB-001/002 may begin as synthetic fixture-only work while Gate 3 discovery
  completes;
- real-content integration waits for reviewed Gate 4 contracts and Gate 6
  normalized snapshot output.

### Shared / platform
Completed and merged:
- CONTRACT-001 — shared JSON Schema foundation
- INFRA-001 — GitHub Actions CI
- INFRA-002 — author identity correction/guard

## 2. Immediate execution order

### Frontend — complete for Gate 2
WEB-004 through WEB-010 are merged. Gemini must not continue to WEB-011 until Gate 2 exits.

### Temporary crawler-worker reassignment
Because OpenCode / Coder A is temporarily unavailable, Gemini may be reassigned **one crawler ticket at a time** as a temporary Coder A substitute.

This is a role reassignment, not a path-boundary exception. While assigned a crawler ticket Gemini must:
- read `docs/AI_CODER_A_PLAYBOOK.md` and follow Coder A rules;
- ignore Coder B ownership for that ticket;
- modify only the paths explicitly allowed by the crawler ticket, normally `services/crawler/**`;
- make no frontend changes;
- start from current reviewed `main`;
- use one branch and one PR for exactly one crawler ticket;
- stop after opening the PR;
- wait for architecture review and merge before receiving the next crawler ticket;
- preserve crawler safety defaults and never enable live networking unless the ticket explicitly requires it.

Do not run OpenCode and Gemini on the same crawler ticket simultaneously. If OpenCode returns while Gemini owns an active crawler ticket, OpenCode waits until that ticket is reviewed and merged or abandoned.

Gate 2 temporary reassignment completed:
1. CRAWL-007 — scope policy
2. CRAWL-008 — robots policy
3. CRAWL-009 — HTTP fetcher
4. CRAWL-010 — snapshot store
5. CRAWL-011 — HTML link extractor
6. CRAWL-012 — link graph persistence
7. CRAWL-013 — scheduler/resume
8. CRAWL-014 — classification registry
9. CRAWL-015 — discovery reports
10. CRAWL-016 — controlled live smoke crawl CLI
11. CRAWL-016A/B — smoke retry/resume hardening and regression coverage

Gate 3 continues the same one-ticket-at-a-time temporary crawler assignment beginning with CRAWL-017 full discovery. Each ticket still requires a separate branch, PR, architecture review, and green CI before the next dependent ticket starts.

## 3. Gate 2 closeout — PASS

Gate 2 closed on 2026-09-26 after all of the following were verified:

### Crawler
- unit suite green;
- default mode makes no live requests;
- live mode requires explicit `--live`;
- default request rate 0.5 req/s;
- concurrency 1;
- GET/HEAD only;
- no auth;
- no form submission;
- deterministic local fixture crawl;
- controlled 50-URL live smoke crawl can start, pause, resume, and stop safely.

### Frontend
- shell and navigation complete with synthetic fixtures only;
- WEB-009 entity layout primitives merged;
- WEB-010 review-mode shell merged;
- accessibility basics preserved;
- no hard-coded institutional facts;
- no premature real-content integration.

### Platform
- Author identity guard green;
- Crawler CI green;
- Contracts CI green;
- Web CI green.

### Controlled live smoke evidence

The reviewed Gate 2 live smoke used the merged CRAWL-016/016A/016B code and the same SQLite database plus run ID across two bounded invocations: first 5 content pages, then 45 more. This verified bounded pause/resume behavior without weakening the safety envelope.

Observed after the combined 50-page run:
- 50 public HTML pages fetched and snapshotted;
- 1,992 URL identities registered;
- 1,118 queueable page candidates remained durable for later discovery;
- 10,303 link observations persisted;
- 7,547 discovery provenance records persisted;
- 286 documents registered and 0 fetched;
- 73 assets registered and 0 fetched;
- 93 external references/services registered and 0 fetched recursively;
- 3 protected-service URLs registered and 0 fetched;
- 343 legacy-template-junk candidates registered and 0 fetched;
- 0 URLs left in fetching;
- 0 registered URLs missing discovery provenance;
- 0 failed-retryable, failed-terminal, or review-required URLs in this smoke sample;
- exactly 50 immutable HTML snapshots plus 50 metadata sidecars stored;
- all seven CRAWL-015 discovery reports generated successfully.

The live smoke retained the documented controls: explicit --live, 0.5 requests/second, concurrency 1, GET/HEAD only, robots policy required, no authentication/forms/persistent cookies/JavaScript, no automatic redirects, no recursive external crawl, and no document/asset bulk download.

Post-merge main CI is green for Author identity guard, Crawler, Contracts, and Web.

## 4. After Gate 2

### Gate 3 — complete public discovery inventory
Primary objective:
Measure the public information estate before freezing selectors, extractors, or final content schemas.

Crawler:
- CRAWL-017 full discovery command
- complete seed union
- stable terminal crawl states
- route-family inventory
- document/asset/external/protected inventories
- malformed/review queues
- failure report
- provenance completeness

Frontend:
- fixture-only exploration may continue where useful;
- no real-content parity claims yet.

### Gate 4 — content contracts and extraction
After Gate 3 evidence freeze:
- CONTRACT-002 — evidence-backed core entity schemas
- CONTRACT-003 — normalized snapshot envelope/versioning
- CRAWL-018..024 — extraction framework and route-specific extractors
- fixture-driven frontend entity templates aligned to reviewed contracts

### Gate 5 — information architecture and migration mapping
- every discovered legacy page gets one explicit disposition:
  - MIGRATE
  - REDIRECT
  - ARCHIVE
  - EXTERNAL_SERVICE
  - BROKEN_LEGACY
  - REVIEW
- CONTRACT-004 migration ledger
- no silent drops

### Gate 6 — content parity alpha
- real normalized public content reaches frontend through repository adapter
- review mode exposes provenance and unresolved anomalies
- parity becomes measurable

### Gates 7–9 — demo release hardening
- search/UX/accessibility/SEO/performance
- QA/security/resilience
- demo release

### Gates 10–13 — only after BIT authorization
- technical discovery
- production integration pilot
- production cutover
- operations

## 5. Worker rules

Every ticket must begin from current reviewed `main`.

Mandatory:
- one ticket per branch;
- one ticket per PR;
- worker does not merge its own PR;
- worker stops after opening the PR;
- no worker crosses owned paths;
- no dependency additions unless ticket explicitly permits them;
- no architecture reinterpretation;
- no protected/private system crawling;
- no LLM rewriting of official institutional facts during ingestion.

Default ownership:
- Coder A / OpenCode: `services/crawler/**`
- Coder B / Gemini: `apps/web/**`, later `packages/ui/**`
- Mobile worker assignment: `apps/mobile/**` through `MOB-*` tickets only
- Shared contracts: dedicated `CONTRACT-*` ticket only
- Platform / `.github/**`: dedicated infra ticket only

## 6. Current worker allocation

### Gemini
Frontend role: Gate 2 shell work is complete. Real-content frontend work remains gated by reviewed Gate 3/4 evidence and contracts.

Temporary crawler role: may execute exactly one approved CRAWL ticket at a time under the Coder A playbook and crawler path restrictions. The next assignment is CRAWL-017 after this Gate 2 closeout is merged.

### OpenCode / Coder A
Standby. Do not duplicate the active Gemini crawler ticket. If reassigned, it starts only from the next unowned reviewed ticket on current main.

## 7. Current definition of success

The near-term success target is not merely a visually improved homepage.

The target is a functioning migration candidate that:
- preserves discovered public content;
- keeps source provenance;
- separates protected services;
- makes unresolved anomalies visible;
- supports deterministic crawling and normalization;
- renders through a reusable modern frontend;
- can be demonstrated cheaply before authorized production integration.

## 8. Review protocol

For every PR the architecture reviewer verifies:
- correct base branch;
- allowed changed-file scope;
- no forbidden dependency or network behavior;
- exact ticket acceptance criteria;
- test/build results;
- GitHub Actions status;
- author identity;
- architecture consistency.

The reviewer returns exactly one merge decision:
- **MERGE**
- **DO NOT MERGE**

No worker proceeds to the next ticket until the current PR is merged and `main` is verified.

## 9. Next action right now

1. Merge this Gate 2 closeout after documentation review and green CI.
2. Assign CRAWL-017 — full discovery command — from the resulting current main.
3. CRAWL-017 must consume the complete locked seed union: official sitemap evidence, recon outlink destinations, homepage/manual seeds, crawler-discovered links, and redirect destinations.
4. Run the full discovery command in controlled resumable mode until every registered in-scope page candidate reaches a stable fetched, excluded, failed, or review-required state.
5. Generate and review the Gate 3 route-family, document, asset, external-service, template-junk, failure, malformed/review, and provenance-completeness inventories.
6. Freeze Gate 3 evidence before CONTRACT-002/003 or route-specific extraction tickets begin.
7. Keep frontend on fixture/review infrastructure until reviewed contracts are available; no shortening or AI rewriting of official BIT public content.

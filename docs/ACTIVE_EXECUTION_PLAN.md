# Active Execution Plan

**Status date:** 2026-09-22  
**Project:** BIT Mesra Public Web Modernization  
**Authority:** Operational companion to `docs/MASTER_SPEC.md` and `docs/EXECUTION_BIBLE.md`  
**Owner:** deveshwarnaskar  
**Current gate:** Gate 2 — Deterministic discovery crawler and frontend shell system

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

Paused:
- CRAWL-007 — scope policy

Reason:
- OpenCode / Coder A is temporarily unavailable.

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

Temporary reassignment starts at:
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

Each ticket requires a separate branch, PR, review, and green CI before the next ticket starts.

## 3. Gate 2 exit blockers

Gate 2 cannot close until all of the following are verified:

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
- Shared contracts: dedicated `CONTRACT-*` ticket only
- Platform / `.github/**`: dedicated infra ticket only

## 6. Current worker allocation

### Gemini
Frontend role: Gate 2 complete; no WEB-011 yet.

Temporary crawler role: may execute exactly one approved CRAWL ticket at a time, beginning with CRAWL-007, under the Coder A playbook and crawler path restrictions.

### OpenCode / Coder A
PAUSED due to token availability.

When OpenCode returns, it resumes from the next unassigned crawler ticket after the currently active Gemini crawler ticket is merged or stopped. Do not duplicate work.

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

1. Assign Gemini temporarily as Coder A for CRAWL-007 only.
2. Gemini reads `docs/AI_CODER_A_PLAYBOOK.md`, branches from current `main`, and changes only approved crawler paths.
3. Gemini opens the CRAWL-007 PR and stops.
4. Architecture reviewer inspects diff, tests, safety behavior, author identity, and CI.
5. If approved, merge and wait for green `main` CI.
6. Repeat one ticket at a time for CRAWL-008 onward only after each prior crawler ticket is reviewed.
7. If OpenCode returns, avoid duplicate ownership: it resumes from the next unassigned crawler ticket.
8. Run a formal Gate 2 exit audit only after CRAWL-016 and all Gate 2 exit criteria are satisfied.

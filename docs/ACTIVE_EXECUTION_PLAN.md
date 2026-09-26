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
- CRAWL-017 — resumable full discovery command (PR #40)
- CRAWL-017A — protected-service classification recovery hardening (PR #48)
- CRAWL-017B — offline Gate 3 status command (PR #49)
- CRAWL-017C — Gate 3 evidence consistency validator (PR #50)
- CRAWL-017D — terminal recognized-media protected-token precision (PR #51)
- CRAWL-017E — exhaust persistent retryable failures (PR #53)
- CRAWL-017F — recover smoke state before robots bootstrap (PR #54)

Gate 2 crawler lane is complete. Gate 3 full discovery implementation (CRAWL-017) and hardening/readiness tooling (CRAWL-017A/B/C/D/E/F) are merged; live Gate 3 full discovery execution is RUNNING/IN PROGRESS (active bounded resume under run ID `gate3-2026-09-26`), not complete.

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
- WEB-011 — fixture-driven homepage structure (PR #42)

Gate 2 frontend lane is complete and WEB-011 is merged. Real-content frontend work remains strictly gated by reviewed Gate 3/4 evidence and contracts; no premature real-content integration.

### Mobile lane
Completed and merged:
- ARCH-006 — mobile application architecture lane (PR #41)
- MOB-001 — Expo mobile application foundation (PR #43)
- MOB-002 — public mobile navigation shell (PR #44)

Architecture controls:
- public mobile app lives under `apps/mobile/**`;
- Expo + React Native + strict TypeScript + Expo Router;
- web and mobile must share the same normalized public-content source of truth;
- no independent mobile crawler, private-system scraping, or duplicated
  institutional facts;
- mobile remains synthetic/fixture-only; real-content integration remains strictly gated by reviewed Gate 4 contracts and Gate 6 normalized snapshot output.

### Shared / platform
Completed and merged:
- CONTRACT-001 — shared JSON Schema foundation
- ARCH-007 — durable project recovery ledger (PR #45)
- INFRA-001 — GitHub Actions CI
- INFRA-002 — author identity correction/guard
- INFRA-004 — mobile application CI (PR #46)
- ARCH-008 — sync active execution state (PR #47)
- ARCH-009 — synchronize Gate 3 recovery ledger (PR #52)

Active documentation ticket:
- ARCH-010 — synchronize durable Gate-3 hardening ledger (branch `arch/ARCH-010-gate3-hardening-ledger`, in progress)

## 2. Immediate execution order

### Frontend and mobile status
WEB-004 through WEB-011 are merged. ARCH-006, MOB-001, and MOB-002 are merged. Real institutional facts must not replace fixtures until crawler extraction/normalization gates establish reviewed evidence.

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

Gate 3 temporary reassignment began with CRAWL-017 full discovery (PR #40, merged), followed by operational hardening and verification tickets CRAWL-017A (PR #48), CRAWL-017B (PR #49), CRAWL-017C (PR #50), CRAWL-017D (PR #51), CRAWL-017E (PR #53), and CRAWL-017F (PR #54). Live Gate 3 bounded discovery is currently RUNNING/IN PROGRESS. Each ticket still requires a separate branch, PR, architecture review, and green CI before the next dependent ticket starts.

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
- Web CI green;
- Mobile CI green.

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

Post-merge main CI is green across all five active jobs: Author identity guard, Crawler, Web, Contracts, and Mobile.

## 4. After Gate 2

### Gate 3 — complete public discovery inventory
Primary objective:
Measure the public information estate before freezing selectors, extractors, or final content schemas.

Crawler:
- CRAWL-017 full discovery command (implementation merged, live execution in progress under run id `gate3-2026-09-26` at runtime root `/home/dev/bit-mesra-runtime/gate3-2026-09-26`)
- CRAWL-017A protected-service classification recovery hardening merged
- CRAWL-017B offline read-only `bit-crawler status` command merged
- CRAWL-017C offline read-only `bit-crawler validate-gate3` validator merged
- CRAWL-017D terminal recognized-media protected-token precision merged
- CRAWL-017E exhaust persistent retryable failures merged (PR #53)
- CRAWL-017F recover smoke state before robots bootstrap merged (PR #54)
- Current read-only status checkpoint (TRANSIENT runtime observation during active invocation):
  - status: `RESUME_REQUIRED`
  - total registered URLs: 15,129
  - remaining work: 1,459
  - fetched: 1,676
  - pending: 167
  - queued: 1,111
  - fetching: 1
  - failed_retryable: 180
  - failed_terminal: 273
  - review_required: 312
  - excluded: 11,409
  - document count: 3,543
  - asset count: 1,184
  - external count: 2,459
  - protected count: 5
  - template junk candidates: 4,158
  - provenance missing count: 0
  - reports present: 13/13
  - missing reports: none
  - queue exhausted: no
- Note on retryable failures: The increase of `failed_retryable` (to 180) during the active invocation is EXPECTED under CRAWL-017E because retryable failures created during the current invocation are intentionally deferred. On the next invocation startup, any row at/over the 3-claim budget is moved to `REVIEW_REQUIRED` (with `error_code=retry_exhausted`) before queueing. This is not a regression.
- Canonical closeout flow:
  `status -> bounded resume(s) until remaining_work == 0 -> validate-gate3 -> human evidence review -> evidence freeze -> Gate 4`
- Note: Gate 3 is RUNNING / NOT COMPLETE; queue exhaustion has not been reached. Do not activate CONTRACT-002/003 or CRAWL-018+.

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

### Gemini / Antigravity
Active coding agent. Frontend and mobile foundation shells (through WEB-011, MOB-001, MOB-002) and CRAWL-017 full discovery implementation and operational hardening/validator tools (CRAWL-017A/B/C/D/E/F) and recovery ledger sync (ARCH-009) are merged. Real-content frontend/mobile work remains strictly gated by reviewed Gate 3/4 evidence and contracts. Currently executing ARCH-010 durable Gate-3 hardening ledger synchronization.

### OpenCode / Coder A
Standby; OpenCode is not currently needed right now unless reassigned. Default ownership model remains preserved (Coder A: `services/crawler/**`, Coder B: `apps/web/**`, mobile: `apps/mobile/**`). If reassigned, it starts only from the next unowned reviewed ticket on current main and must not duplicate active tickets.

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

Canonical Gate-3 closeout flow:
`status -> bounded resume(s) until remaining_work == 0 -> validate-gate3 -> human evidence review -> evidence freeze -> Gate 4`

1. Await completion of the active bounded CRAWL-017 discovery invocation under run ID `gate3-2026-09-26` at runtime root `/home/dev/bit-mesra-runtime/gate3-2026-09-26`.
2. Update local `main` to origin `main` (merge commit `dedade5`).
3. Run strictly read-only status inspection:
   ```bash
   bit-crawler status \
     --db /home/dev/bit-mesra-runtime/gate3-2026-09-26/crawler.db \
     --reports-dir /home/dev/bit-mesra-runtime/gate3-2026-09-26/reports
   ```
4. If readiness status is `RESUME_REQUIRED`: resume CRAWL-017 bounded discovery execution with the same SQLite database and run ID until every registered in-scope candidate reaches a stable terminal state (`remaining_work == 0`, `pending + queued + fetching + failed_retryable == 0`).
5. If readiness status is `READY_FOR_GATE3_REVIEW`: execute strictly read-only Gate 3 evidence consistency validator:
   ```bash
   bit-crawler validate-gate3 \
     --db /home/dev/bit-mesra-runtime/gate3-2026-09-26/crawler.db \
     --reports-dir /home/dev/bit-mesra-runtime/gate3-2026-09-26/reports
   ```
6. Only after mechanical PASS from `validate-gate3` and complete human evidence review may Gate 3 be marked complete/closed.
7. Freeze Gate 3 evidence before CONTRACT-002 (entity schemas), CONTRACT-003 (snapshot envelope), or route-specific extraction tickets (CRAWL-018+) begin.
8. Keep web and mobile strictly on synthetic fixture infrastructure until reviewed contracts are available; preserve all safety controls and no-real-content-before-evidence rules; no shortening or AI rewriting of official BIT public content.

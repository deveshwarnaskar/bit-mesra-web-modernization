# BIT Mesra modernization — current project state

Last reconstructed: 2026-09-26
Repository: deveshwarnaskar/bit-mesra-web-modernization

This file is a recovery checkpoint, not a replacement for the master specification or execution bible. GitHub remains authoritative for merged work.

## Verified merged milestones

- Gate 2 is closed / PASS.
- Gate 3 remains active and NOT complete (mechanically READY FOR OWNER REVIEW; human owner review pending; Gate 3 is NOT yet closed).
- PR #39 — ARCH-005: close Gate 2 and enter Gate 3.
- PR #40 — CRAWL-017: resumable full discovery command.
- PR #41 — ARCH-006: mobile application architecture lane.
- PR #42 — WEB-011: fixture-driven homepage structure.
- PR #43 — MOB-001: Expo mobile application foundation.
- PR #44 — MOB-002: public mobile navigation shell (merged as `e0fa684e7afe101e73fb57c740f913934d5d5b5e`).
- PR #45 — ARCH-007: durable project recovery ledger (merged as `bdb83a09bb7678019022c6e4378a98aab17c8856`).
- PR #46 — INFRA-004: mobile application CI (merged as `972da8700bd6f53694c43a20e8ffec768104b0c4`).
- PR #47 — ARCH-008: sync active execution state (merged as `17e632d7331fcf99cb4a74715e8a7994811c7487`).
- PR #48 — CRAWL-017A: harden protected-service classification recovery (merged as `e04b626398200010127c3404ba86885c9f886020`).
- PR #49 — CRAWL-017B: add offline Gate 3 status command (merged as `98b53f3140808a08d5beb3fc9860a7815cf06b54`).
- PR #50 — CRAWL-017C: add Gate 3 evidence consistency validator (merged as `417c8b964faf9c8e20e8727a619917d4d07c6023`).
- PR #51 — CRAWL-017D: refine terminal media protected-token classification (merged as `04b055be6e1a8412181582afd21a35ec6fcb31c5`).
- PR #52 — ARCH-009: synchronize Gate 3 recovery ledger (merged as `0b1c215a2f3f78df49b25b03ab680dce952f9dab`).
- PR #53 — CRAWL-017E: exhaust persistent retryable failures (merged as `d3536e84f6528ef1d7ea33344d868d9b95442306`).
- PR #54 — CRAWL-017F: recover smoke state before robots bootstrap (merged as `dedade55c03768930c830b965233c287ed052ec9`).
- PR #55 — ARCH-010: sync Gate 3 retry hardening ledger (merged as `816df4a1cfd84c847e3b1ff19738b72351b4ed82`).
- ARCH-011 is current documentation ticket (prepare final Gate 3 owner review packet), not yet merged.
- No Gate 4 activation; Gate 4, CONTRACT-002/003, and CRAWL-018+ remain strictly blocked pending human owner review sign-off and separate Gate-3 closure ticket.

Current GitHub CI surface includes five active green jobs across PRs #48–#55: Author identity guard, Crawler, Web, Contracts, and Mobile.

## Current lanes

### Crawler lane
- CRAWL-017 implementation is merged; Gate 3 full discovery uses textual run id `gate3-2026-09-26` with runtime root `/home/dev/bit-mesra-runtime/gate3-2026-09-26`.
- Hardening and operational verification commands merged:
  - **CRAWL-017A**: fixed overbroad protected-service classification affecting incidental ERP/account words in public content slugs/filenames; preserved genuine login/auth protection; added narrow reconciliation recovery of previously protected_service EXCLUDED rows only when recomputed as safe internal PAGE with no fetch/status/error evidence; documents/assets corrected from false protected_service remain EXCLUDED/register-only.
  - **CRAWL-017B**: added `bit-crawler status --db <path> [--reports-dir <path>]` in strictly read-only SQLite mode (`mode=ro`). Readiness states include `DB_BUSY`, `RESUME_REQUIRED`, `PROVENANCE_REVIEW_REQUIRED`, `REPORTS_REQUIRED`, and `READY_FOR_GATE3_REVIEW`. Status never closes Gate 3 mechanically and explicitly requires human review.
  - **CRAWL-017C**: added `bit-crawler validate-gate3 --db <path> --reports-dir <path>` for strictly read-only evidence consistency validation. Checks queue exhaustion, provenance completeness, internal classification completeness, report/DB count and schema consistency across all 13 artifacts, anomaly inventory accounting, route-family inventory, and protected/out-of-scope crawl safety. Mechanical PASS explicitly requires human evidence review.
  - **CRAWL-017D**: refined scope policy following Gate-3 evidence showing `https://bitmesra.ac.in/UploadedDocuments/admince/files/ERP.pdf` was the only recognized-media protected_service false positive (discovered from public fetched parent `/edudepartment/content/1/69/547`, fetch_count=0, no status/error). Terminal recognized media filenames no longer become protected solely because filename stem is a protected token; protected parent directories, host signals, and query signals remain strictly protected.
  - **CRAWL-017E**: exhaust persistent retryable failures (merged as `d3536e84f6528ef1d7ea33344d868d9b95442306`). Total scheduler claim budget set to 3 (initial claim + up to 2 cross-invocation retries). `FAILED_RETRYABLE` rows with `fetch_count >= 3` transition at invocation startup to `REVIEW_REQUIRED` with `error_code=retry_exhausted`. Same-invocation retry deferral remains intact; SafeFetcher internal retry behavior unchanged; no schema or network-safety changes. Full crawler suite reported 892 passed before PR. Motivated by live Gate-3 evidence where 108 sampled `FAILED_RETRYABLE` rows (all HTTP 500) had `fetch_count` distributed up to 6 (81 rows >= 3, 55 >= 4, 31 >= 5), proving cross-invocation retry non-convergence. Verified first runtime effect upon CRAWL-017E startup: `failed_retryable` dropped to 56 and `review_required` rose to 310, moving over-budget retryables out of active work.
  - **CRAWL-017F**: recover smoke state before robots bootstrap (merged as `dedade55c03768930c830b965233c287ed052ec9`). In `SmokeOrchestrator`, `recover_interrupted()` and `exhaust_retryable()` now execute offline before robots bootstrap. Static convergence audit found zero additional Gate-3 blockers; audit conclusion: "No additional Gate-3 convergence blocker found in static code audit." Only smoke-only risk was resolved by F; no robots policy, HTTP, retry-budget, or Gate-3 Discovery behavior changes.
- Canonical operator checks: `bit-crawler status` and `bit-crawler validate-gate3` are the canonical commands for inspecting Gate-3 progress and evidence consistency.
- **Final read-only status checkpoint (Queue exhausted, mechanical PASS, owner review pending)**:
  - run id: `gate3-2026-09-26`
  - runtime root: `/home/dev/bit-mesra-runtime/gate3-2026-09-26`
  - final DB: `/home/dev/bit-mesra-runtime/gate3-2026-09-26/crawler.db`
  - final reports: `/home/dev/bit-mesra-runtime/gate3-2026-09-26/reports`
  - frozen operator outputs:
    - `/home/dev/bit-mesra-runtime/gate3-2026-09-26/FINAL_STATUS_OUTPUT.txt`
    - `/home/dev/bit-mesra-runtime/gate3-2026-09-26/FINAL_VALIDATE_GATE3_OUTPUT.txt`
  - status: `READY_FOR_GATE3_REVIEW`
  - total registered URLs: 22,091
  - remaining work: 0
  - fetched: 2,475
  - pending: 0
  - queued: 0
  - fetching: 0
  - failed_retryable: 0
  - failed_terminal: 1,000 (all HTTP 404 client errors)
  - review_required: 629 (exact decomposition: 340 retry_exhausted HTTP 500 + 278 redirects [259 x 307, 19 x 301] + 11 unexpected_content_type HTTP 200)
  - excluded: 17,987
  - document count: 6,195 (5,926 pdf, 145 docx, 72 doc, 31 xlsx, 15 pptx, 6 xls)
  - asset count: 1,439 (1,031 jpg, 203 png, 185 jpeg, 12 js, 6 css, 2 gif)
  - external count: 4,881 (4,559 external_reference + 322 external_service across 762 external hosts)
  - protected count: 5 (all 5 excluded, 0 fetched)
  - template junk candidates: 5,402
  - provenance missing count: 0 (provenance_completeness.csv has zero data rows)
  - queue exhausted: yes
  - reports present: 13/13
  - missing reports: none
  - unfetched candidates: 0 (unfetched_candidates.csv has zero data rows)
  - broken http response count: 1,340
  - route family count: 113 (25 known, 88 unknown covering 530 URLs; summary classification unknown = 0)
- **Validator result**:
  - `bit-crawler validate-gate3`: result: `PASS`
  - Checks passed: 9/9
  - Checks failed: 0
  - Failure codes: none
  - Exact validator wording confirms: "Mechanical Gate-3 evidence checks passed. Human evidence review is still required before Gate 3 may be closed or Gate 4 started."
- **Owner review packet**:
  - Comprehensive evidence breakdown and owner decision matrix are prepared in `docs/history/GATE3_OWNER_REVIEW_2026-09-26.md`.
- **Gate 3 status**:
  - Gate 3 is mechanically READY FOR OWNER REVIEW, NOT COMPLETE.
  - Human owner review and explicit acceptance of the decision matrix remain pending.
  - Gate 3 is NOT yet closed.
  - No Gate 4 activation; CONTRACT-002, CONTRACT-003, and CRAWL-018+ remain strictly blocked.

### Web lane
- WEB-011 is merged.
- Real institutional facts must not replace fixtures until crawler extraction/normalization gates establish reviewed evidence.

### Mobile lane
- ARCH-006, MOB-001, and MOB-002 are merged.
- Mobile remains synthetic/fixture-only until the shared evidence-backed contract is ready.
- No private/student/staff system integration is permitted.

### Infrastructure lane
- INFRA-004 is merged.
- GitHub CI surface includes five active jobs: Author identity, Crawler, Web, Contracts, and Mobile.
- It must not contain deployment credentials, EAS release work, or production integration.

## Recovery rules

After any ChatGPT, Antigravity, browser, or remote-control disconnect:

1. `git fetch origin --prune`
2. Inspect `git worktree list --porcelain`
3. Inspect `gh pr list --state open`
4. Inspect recent merged PRs on GitHub
5. Compare runtime directories against this checkpoint
6. Preserve interrupted databases/logs before attempting recovery
7. Resume only from verified branch and runtime state, not from remembered chat text
8. **Durable authority rule**: Conversational chat transcripts and Antigravity UI states are volatile supporting evidence only; Git commit history, GitHub PRs/checks, and on-disk runtime files are authoritative.
9. Recovery after stream loss should use final status/validator frozen output plus owner review packet (`docs/history/GATE3_OWNER_REVIEW_2026-09-26.md`).

## Agent orchestration rules

- Use detailed one-ticket prompts with explicit allowed and forbidden paths.
- Coding agents do not merge their own PRs.
- Verification is bounded: fix the specific failure, rerun that command, then perform one final verification sequence.
- Do not let an agent silently widen scope.
- Use WSL for repository commands, Python, pnpm, Git, GitHub CLI, and OpenCode.
- The Windows Antigravity GUI may orchestrate WSL worktrees, but repository truth is checked from CLI.
- When Antigravity is already working, inspect whether a message is queued before issuing the second force-send action.
- Never blindly click the send control twice.
- Worker allocation: OpenCode is not currently needed; Gemini/Antigravity is the active coding agent unless reassigned. Preserve default ownership model.
- Do not add secrets or ephemeral tokens to repository documents or environment.

## Next gate condition

Canonical Gate-3 closeout flow:
mechanical PASS (`validate-gate3` 9/9) -> owner evidence review (`docs/history/GATE3_OWNER_REVIEW_2026-09-26.md`) -> separate Gate-3 closure/evidence-freeze ticket -> Gate 4.

Do not start evidence-dependent Gate 4 implementation solely because a prior chat says Gate 3 finished. Gate 3 is NOT complete and Gate 3 is NOT yet closed. Mechanical validation has passed (9/9), but project governance strictly requires human owner review and explicit acceptance of the decision matrix before a separate ticket marks Gate 3 closed and activates Gate 4.

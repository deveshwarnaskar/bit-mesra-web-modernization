# Recovery record — 2026-09-26 stream continuation

## 1. Incident

During active Gate-3 full discovery execution and crawler hardening, a ChatGPT / input-stream context loss and connection interruption occurred. The volatile chat stream lost recent conversational dialogue, presenting an incomplete or rolled-back interaction state.

As previously demonstrated during the initial recovery incident (`docs/history/RECOVERY_2026-09-26.md`), conversational transcripts and client chat windows are volatile, subject to silent truncation, rollback, and stream resets. They must never serve as the authoritative record of project progress.

Recovery was executed strictly by reconstructing verified state from Git commits, GitHub pull requests and CI logs, worktree states, and on-disk runtime artifacts:
- Antigravity was verified through the Windows GUI and verified against WSL repository state.
- Pull request #51 (`CRAWL-017D`) had already finished local verification during the stream interruption and was subsequently reviewed and merged independently on GitHub.
- The active Gate-3 bounded `CRAWL-017` crawler process was inspected and confirmed still running without interruption in the background.
- This durable ledger entry was created to record authoritative facts and prevent future context loss across chat sessions and coding agents.

## 2. Verified repository state

- Gate 2 remains closed / PASS.
- Gate 3 remains active and NOT complete.
- Author identity guard is active and enforced (`deveshwarnaskar` / `deveshwarnaskar3@gmail.com`).
- All five GitHub Actions CI jobs are active and green across all recent PRs: Author identity guard, Crawler, Web, Contracts, and Mobile.

Merged pull requests following the ARCH-007 / INFRA-004 checkpoint:
- **PR #47 — ARCH-008: sync active execution state**
  - Merge commit: `17e632d7331fcf99cb4a74715e8a7994811c7487` (`17e632d`).
  - Synchronized active execution plan and project state with Gate-3 runtime reality.
- **PR #48 — CRAWL-017A: harden protected-service classification recovery**
  - Merge commit: `e04b626398200010127c3404ba86885c9f886020` (`e04b626`).
  - Corrected overbroad protected-service classification that was triggered by incidental ERP/account words in public content slugs and filenames.
  - Preserved genuine ERP/login/auth protected-service invariants.
  - Added narrow reconciliation recovery of previously `protected_service` EXCLUDED rows only when recomputed as safe internal PAGE with no fetch/status/error evidence.
  - Documents and assets corrected from false `protected_service` remain EXCLUDED/register-only.
  - Full crawler test suite passed (807 passed). All 5 CI jobs green.
- **PR #49 — CRAWL-017B: add offline Gate 3 status command**
  - Merge commit: `98b53f3140808a08d5beb3fc9860a7815cf06b54` (`98b53f3`).
  - Added deterministic, strictly read-only CLI command: `bit-crawler status --db <path> [--reports-dir <path>]`.
  - Strictly read-only SQLite mode (`mode=ro`); never executes migrations or write transactions; zero network requests.
  - Evaluates readiness states: `DB_BUSY` (exit 4), `RESUME_REQUIRED` (exit 3), `PROVENANCE_REVIEW_REQUIRED` (exit 3), `REPORTS_REQUIRED` (exit 3), and `READY_FOR_GATE3_REVIEW` (exit 0).
  - Inspects on-disk presence of all 13 required Gate-3 report artifacts.
  - Emphasizes that status check never closes Gate 3 mechanically and explicitly requires human review.
  - Full crawler test suite passed (825 passed). All 5 CI jobs green.
- **PR #50 — CRAWL-017C: add Gate 3 evidence consistency validator**
  - Merge commit: `417c8b964faf9c8e20e8727a619917d4d07c6023` (`417c8b9`).
  - Added deterministic, strictly read-only CLI command: `bit-crawler validate-gate3 --db <path> --reports-dir <path>`.
  - Strictly read-only SQLite mode (`mode=ro`); zero mutation of database or report artifacts; handles locked DB with `DB_BUSY` (exit 4).
  - Validates Execution-Bible Gate-3 criteria: queue stability (`remaining_work == 0`), provenance completeness (`provenance_missing_count == 0`), internal classification completeness on all `bitmesra.ac.in` URLs, non-empty route-family inventory, failure/anomaly inventory accounting (`failures.csv` and `malformed_review.csv`), report/DB count and schema consistency across all 13 artifacts, and crawl safety invariants (no `protected_service` or out-of-scope host fetched).
  - Explicitly states that mechanical validation PASS does not close Gate 3; human evidence review is required.
  - Full crawler test suite passed (852 passed). All 5 CI jobs green.
- **PR #51 — CRAWL-017D: refine terminal media protected-token classification**
  - Merge commit: `04b055be6e1a8412181582afd21a35ec6fcb31c5` (`04b055b`).
  - Gate-3 evidence showed `https://bitmesra.ac.in/UploadedDocuments/admince/files/ERP.pdf` was the sole recognized-media `protected_service` false positive (discovered from public fetched parent `/edudepartment/content/1/69/547`, fetch_count=0, no status/error).
  - Refined scope policy so terminal recognized media filenames no longer classify as protected solely because the filename stem is a protected token.
  - Preserved protected parent directories (`/login/manual.pdf`, `/erp/app.js`), host signals (`erp.bitmesra.ac.in`), and query signals (`/ERP.pdf?auth=required`).
  - Scope tests passed (105 passed); full crawler suite passed (860 passed). All 5 CI jobs green.
- **PR #52 — ARCH-009: synchronize Gate 3 recovery ledger**
  - Merge commit: `0b1c215a2f3f78df49b25b03ab680dce952f9dab` (`0b1c215`).
  - Synchronized recovery ledger with Gate-3 operational state.
- **PR #53 — CRAWL-017E: exhaust persistent retryable failures**
  - Implementation commit: `812b017`. Merge commit: `d3536e84f6528ef1d7ea33344d868d9b95442306` (`d3536e8`).
  - Exhausted persistent retryable failures across invocations. All five CI jobs green.
- **PR #54 — CRAWL-017F: recover smoke state before robots bootstrap**
  - Implementation commit: `9af13b1`. Comment follow-up: `e24d2d8`. Merge commit: `dedade55c03768930c830b965233c287ed052ec9` (`dedade5`).
  - Hardened smoke recovery order before robots bootstrap. All five CI jobs green.

## 3. Verified runtime state

> [!IMPORTANT]
> The numbers below reflect a **transient runtime observation** taken while a bounded CRAWL-017 discovery invocation is actively running. They are NOT final, terminal, or committed repository facts.

- Gate-3 run id: `gate3-2026-09-26`
- Runtime root: `/home/dev/bit-mesra-runtime/gate3-2026-09-26`
- Active process status: A bounded CRAWL-017 invocation is actively executing. It was confirmed running and was not interrupted.
- Latest read-only status checkpoint inspected while the invocation is actively running:
  - status: `RESUME_REQUIRED`
  - total registered URLs: 12,494
  - remaining work: 1,679
  - fetched: 1,359
  - pending: 217
  - queued: 1,310
  - fetching: 1
  - failed_retryable: 151
  - failed_terminal: 155
  - review_required: 222
  - excluded: 9,079
  - document_count: 3,015
  - asset_count: 1,082
  - external_count: 1,644
  - protected_count: 6
  - template_junk_count: 3,273
  - provenance_missing_count: 0
  - queue_exhausted: no
  - reports checked: yes
  - report files present: 13/13
  - missing reports: none

Because `fetching: 1` and the bounded invocation is active, this is an intermediate checkpoint. Gate 3 is NOT complete, queue exhaustion has not been reached, and Gate 3 will not be closed until all work is resolved and reviewed.

## 4. Agent orchestration state

- Antigravity GUI and WSL development environment are verified intact and operational.
- Coding agent (Gemini/Antigravity) operates strictly under single-ticket scope with explicit allowed paths and no scope creep.
- Coding agents do not merge their own PRs.
- OpenCode / Coder A remains on standby; default ownership model is preserved.
- All Git operations, builds, tests, and CLI checks run in WSL.
- Antigravity UI interactions are guarded: check whether a message is queued before any force-send action; never click send twice blindly.
- Conversational chat UI is treated strictly as supporting evidence; Git, GitHub, and on-disk runtime files are authoritative.

## 5. Exact bounded next actions

Once the active bounded `CRAWL-017` discovery invocation finishes:
1. Update local `main` to merged `origin/main` at `04b055b`.
2. Run strictly read-only status check:
   ```bash
   bit-crawler status \
     --db /home/dev/bit-mesra-runtime/gate3-2026-09-26/crawler.db \
     --reports-dir /home/dev/bit-mesra-runtime/gate3-2026-09-26/reports
   ```
3. If readiness status is `RESUME_REQUIRED`: resume CRAWL-017 with the identical run ID (`gate3-2026-09-26`), database path, evidence directory, storage root, and reports directory.
4. If readiness status is `READY_FOR_GATE3_REVIEW`: execute strictly read-only evidence consistency validator:
   ```bash
   bit-crawler validate-gate3 \
     --db /home/dev/bit-mesra-runtime/gate3-2026-09-26/crawler.db \
     --reports-dir /home/dev/bit-mesra-runtime/gate3-2026-09-26/reports
   ```
5. Only after mechanical PASS from `validate-gate3` and subsequent human evidence review may Gate 3 close and Gate 4 begin.

## 6. What must NOT be inferred

- Do NOT infer that Gate 3 is complete, closed, or PASS.
- Do NOT infer that the transient active numbers (e.g., 12,494 registered URLs, 1,359 fetched, 1,679 remaining work, 1 fetching) represent final or terminal counts.
- Do NOT infer that the active crawler process was stopped, crashed, or completed.
- Do NOT infer that Gate 4 work (CONTRACT-002, CONTRACT-003, CRAWL-018+ extraction) is active or authorized.
- Do NOT infer that conversational chat memory or Antigravity UI transcript is authoritative. Git commit history, GitHub PRs/checks, and runtime filesystem evidence are the sole authoritative sources of project truth.

## 7. Subsequent Gate-3 retry convergence hardening

Following the merge of PR #52 (ARCH-009: synchronize Gate 3 recovery ledger, merge commit `0b1c215a2f3f78df49b25b03ab680dce952f9dab`), active Gate-3 full discovery execution revealed a concrete operational risk regarding persistent retryable failures, leading to two hardening pull requests (PR #53 and PR #54).

### 7.1. PR #53 (CRAWL-017E) — Exhaust persistent retryable failures

- **Why it was necessary**:
  During bounded Gate-3 crawl invocations, safe same-invocation retry deferral ensured that URLs failing with transient errors (such as HTTP 500) were deferred rather than retried immediately in an aggressive loop. However, across successive invocations, rows in `FAILED_RETRYABLE` were repeatedly re-queued without an upper claim ceiling, preventing the queue from converging to zero.
- **Live evidence showing fetch_count up to 6**:
  Inspection of the live SQLite database (`/home/dev/bit-mesra-runtime/gate3-2026-09-26/crawler.db`) sampled 108 `FAILED_RETRYABLE` rows before the fix. All 108 failures were `http_server_error` / HTTP 500. Their `fetch_count` distribution was:
  - `fetch_count = 2`: 27 rows
  - `fetch_count = 3`: 26 rows
  - `fetch_count = 4`: 24 rows
  - `fetch_count = 5`: 15 rows
  - `fetch_count = 6`: 16 rows
  In total, 81 rows had `fetch_count >= 3`, 55 had `fetch_count >= 4`, and 31 had `fetch_count >= 5`. This verified that cross-invocation retry non-convergence was an actual runtime reality that would prevent Gate-3 queue exhaustion.
- **Implementation (commit `812b017`, merged in PR #53 `d3536e84f6528ef1d7ea33344d868d9b95442306`)**:
  - Established a total scheduler claim budget of 3 (initial claim + up to 2 cross-invocation retries).
  - During invocation startup, `FAILED_RETRYABLE` rows with `fetch_count >= 3` are transitioned to `REVIEW_REQUIRED` with `error_code=retry_exhausted`.
  - Same-invocation retry deferral remains intact.
  - SafeFetcher internal retry behavior remains unchanged.
  - No database schema migrations or network-safety alterations.
  - Full crawler test suite reported 892 passed prior to PR; all five CI jobs passed green.
- **Verified runtime effect after CRAWL-017E startup**:
  Immediately upon starting the next discovery invocation under CRAWL-017E:
  - `failed_retryable` dropped from over 100 down to 56;
  - `review_required` rose to 310;
  - This confirmed that over-budget retryable rows were deterministically transitioned out of active queue work into `REVIEW_REQUIRED` instead of being retried indefinitely.

### 7.2. PR #54 (CRAWL-017F) — Smoke state recovery before robots bootstrap

- A comprehensive, read-only static convergence audit was conducted across the crawler codebase to identify any remaining blockers to Gate-3 queue exhaustion or state recovery.
- **Static convergence audit conclusion**: "No additional Gate-3 convergence blocker found in static code audit."
- The audit revealed exactly one minor operational risk in `SmokeOrchestrator`: robots bootstrap occurred before interrupted-state recovery.
- **Implementation (commit `9af13b1`, comment follow-up `e24d2d8`, merged in PR #54 `dedade55c03768930c830b965233c287ed052ec9`)**:
  - `SmokeOrchestrator` now executes `recover_interrupted()` and `exhaust_retryable()` strictly offline before robots bootstrap.
  - Zero changes to robots policy, HTTP fetcher, retry budget, or Gate-3 Discovery orchestrator behavior.
  - All five CI jobs passed green.

### 7.3. Current transient active Gate-3 checkpoint

> [!IMPORTANT]
> The numbers below reflect a **transient runtime observation** taken while a bounded CRAWL-017 discovery invocation is actively running. They are NOT final, terminal, or committed repository facts. Gate 3 is NOT complete.

- Run ID: `gate3-2026-09-26`
- Runtime root: `/home/dev/bit-mesra-runtime/gate3-2026-09-26`
- Status: `RESUME_REQUIRED`
- Total registered URLs: 15,129
- Remaining work: 1,459
- Fetched: 1,676
- Pending: 167
- Queued: 1,111
- Fetching: 1
- Failed retryable: 180
- Failed terminal: 273
- Review required: 312
- Excluded: 11,409
- Document count: 3,543
- Asset count: 1,184
- External count: 2,459
- Protected count: 5
- Template junk candidates: 4,158
- Provenance missing count: 0
- Reports present: 13/13
- Missing reports: none
- Queue exhausted: no

**Interpretation of retryable failures**:
The increase of `failed_retryable` to 180 during the active invocation is EXPECTED under CRAWL-017E because retryable failures encountered during the current invocation are intentionally deferred. On the next invocation startup, any row at or over the 3-claim budget is moved to `REVIEW_REQUIRED` (with `error_code=retry_exhausted`) before queueing. This is not a regression.

### 7.4. Exact bounded next actions

Once the active bounded `CRAWL-017` discovery invocation finishes:
1. Update local `main` to merged `origin/main` at `dedade5` (PR #54).
2. Run strictly read-only status check:
   ```bash
   bit-crawler status \
     --db /home/dev/bit-mesra-runtime/gate3-2026-09-26/crawler.db \
     --reports-dir /home/dev/bit-mesra-runtime/gate3-2026-09-26/reports
   ```
3. If readiness status is `RESUME_REQUIRED`: resume CRAWL-017 bounded discovery execution with the same SQLite database and run ID until `remaining_work == 0` (`pending + queued + fetching + failed_retryable == 0`).
4. If readiness status is `READY_FOR_GATE3_REVIEW`: execute strictly read-only evidence consistency validator:
   ```bash
   bit-crawler validate-gate3 \
     --db /home/dev/bit-mesra-runtime/gate3-2026-09-26/crawler.db \
     --reports-dir /home/dev/bit-mesra-runtime/gate3-2026-09-26/reports
   ```
5. Only after mechanical PASS from `validate-gate3` and subsequent human evidence review may Gate 3 close and Gate 4 begin.

### 7.5. Authority and evidence hierarchy reminder

Conversational chat transcripts and Antigravity UI states are volatile supporting evidence only; Git commit history, GitHub PRs/checks, and on-disk runtime files are authoritative. Decisions, status claims, and recovery must be driven solely by verifiable repository and filesystem evidence.

# BIT Mesra modernization — current project state

Last reconstructed: 2026-09-26
Repository: deveshwarnaskar/bit-mesra-web-modernization

This file is a recovery checkpoint, not a replacement for the master specification or execution bible. GitHub remains authoritative for merged work.

## Verified merged milestones

- Gate 2 is closed / PASS.
- PR #39 — ARCH-005: close Gate 2 and enter Gate 3.
- PR #40 — CRAWL-017: resumable full discovery command.
- PR #41 — ARCH-006: mobile application architecture lane.
- PR #42 — WEB-011: fixture-driven homepage structure.
- PR #43 — MOB-001: Expo mobile application foundation.
- PR #44 — MOB-002: public mobile navigation shell (merged as e0fa684e7afe101e73fb57c740f913934d5d5b5e).
- PR #45 — ARCH-007: durable project recovery ledger (merged as bdb83a09bb7678019022c6e4378a98aab17c8856).
- PR #46 — INFRA-004: mobile application CI (merged as 972da8700bd6f53694c43a20e8ffec768104b0c4).

Current GitHub CI surface now includes five active jobs: Author identity guard, Crawler, Web, Contracts, and Mobile.

## Current lanes

Crawler lane:
- CRAWL-017 implementation is merged.
- Gate 3 full discovery uses textual run id `gate3-2026-09-26`.
- Runtime root: `/home/dev/bit-mesra-runtime/gate3-2026-09-26`.
- The run is resumable and restricted to the reviewed CRAWL-017 safety policy.
- Completed bounded Gate-3 checkpoint (first post-recovery bounded CRAWL-017 invocation completed cleanly):
  - total_urls: 7,180
  - fetched: 565
  - excluded: 4,798
  - failed_retryable: 31
  - failed_terminal: 34
  - review_required: 214
  - pending: 474
  - queued: 1,064
  - fetching: 0
  - unfetched_candidate_count: 1,569
  - provenance_missing_count: 0
  - document_count: 1,368
  - asset_count: 981
  - protected_service_count: 9
  - route_family_count: 103
  - known_route_family_count: 25
  - unknown_route_family_count: 78
- SQLite integrity was verified OK and no hot journal remained after that completed invocation.
- Gate 3 status: A subsequent bounded CRAWL-017 resume is currently active. Gate 3 is NOT complete; queue exhaustion has not been reached. Gate 3 remains incomplete until `pending + queued + fetching + failed_retryable == 0` and final Gate-3 reports are reviewed and verified.

Web lane:
- WEB-011 is merged.
- Real institutional facts must not replace fixtures until crawler extraction/normalization gates establish reviewed evidence.

Mobile lane:
- ARCH-006, MOB-001, and MOB-002 are merged.
- Mobile remains synthetic/fixture-only until the shared evidence-backed contract is ready.
- No private/student/staff system integration is permitted.

Infrastructure lane:
- INFRA-004 is merged.
- GitHub CI surface includes five active jobs: Author identity, Crawler, Web, Contracts, and Mobile.
- It must not contain deployment credentials, EAS release work, or production integration.

## Recovery rules

After any ChatGPT, Antigravity, browser, or remote-control disconnect:

1. git fetch origin --prune
2. inspect git worktree list --porcelain
3. inspect gh pr list --state open
4. inspect recent merged PRs
5. compare runtime directories against this checkpoint
6. preserve interrupted databases/logs before attempting recovery
7. resume only from verified branch/runtime state, not from remembered chat text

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

Do not start evidence-dependent Gate 4 implementation solely because a prior chat says Gate 3 finished. Confirm the Gate 3 discovery run, reports, integrity, and owner review from repository/runtime evidence first (`pending + queued + fetching + failed_retryable == 0`).

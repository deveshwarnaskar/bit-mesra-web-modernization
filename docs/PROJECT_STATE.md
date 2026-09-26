# BIT Mesra modernization — current project state

Last reconstructed: 2026-09-26
Repository: deveshwarnaskar/bit-mesra-web-modernization

This file is a recovery checkpoint, not a replacement for the master specification or execution bible. GitHub remains authoritative for merged work.

## Verified merged milestones

- PR #39 — ARCH-005: close Gate 2 and enter Gate 3.
- PR #40 — CRAWL-017: resumable full discovery command.
- PR #41 — ARCH-006: mobile application architecture lane.
- PR #42 — WEB-011: fixture-driven homepage structure.
- PR #43 — MOB-001: Expo mobile application foundation.
- PR #44 — MOB-002: public mobile navigation shell.

PR #44 merged as e0fa684e7afe101e73fb57c740f913934d5d5b5e.

## Current lanes

Crawler lane:
- Gate 3 full discovery uses textual run id gate3-2026-09-26.
- Runtime root: /home/dev/bit-mesra-runtime/gate3-2026-09-26.
- The run is resumable and restricted to the reviewed CRAWL-017 safety policy.

Web lane:
- WEB-011 is merged.
- Real institutional facts must not replace fixtures until crawler extraction/normalization gates establish reviewed evidence.

Mobile lane:
- MOB-001 and MOB-002 are merged.
- Mobile remains synthetic/fixture-only until the shared evidence-backed contract is ready.
- No private/student/staff system integration is permitted.

Infrastructure lane:
- infra/INFRA-004-mobile-ci adds first-class mobile CI.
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

## Next gate condition

Do not start evidence-dependent Gate 4 implementation solely because a prior chat says Gate 3 finished. Confirm the Gate 3 discovery run, reports, integrity, and owner review from repository/runtime evidence first.

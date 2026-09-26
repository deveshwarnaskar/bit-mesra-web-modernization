# Project history ledger

This directory is the durable recovery ledger for the BIT Mesra modernization project.

Chat transcripts, Antigravity conversations, and Desktop Commander session history are useful working context, but they are not authoritative because they can be truncated, rolled back, or lost after a client restart.

The authoritative order for recovery is:

1. Git commit history and branch refs.
2. GitHub pull requests, merge commits, and CI results.
3. Versioned project-state records in this directory.
4. Runtime evidence directories and checksums.
5. Tool/session transcripts only as supporting evidence.

Every recovery note must distinguish verified repository facts from transient runtime observations.

## Operating convention

- Add a dated recovery note after any material context-loss incident.
- Update docs/PROJECT_STATE.md whenever a gate closes, a major ticket merges, or a long-running data operation changes phase.
- Record exact PR numbers, branch names, merge commits, runtime paths, and bounded next actions.
- Never store credentials, tokens, private BIT data, or user secrets here.
- Do not treat an AI conversation as proof that work was committed or merged.
- Before resuming work after a disconnect, run git fetch --prune, inspect open PRs, inspect worktrees, and compare against docs/PROJECT_STATE.md.
- If runtime state is interrupted, preserve a checksum-backed copy before recovery or mutation.

The ledger is intentionally small and human-readable so another chat or coding agent can reconstruct state without replaying old transcripts.

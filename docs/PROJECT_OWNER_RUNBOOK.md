# Project Owner Runbook - What You Do, Step by Step

This file is written for a beginner project owner coordinating two low-reasoning AI coders.

## Your role
You are not expected to type every line of code. Your job is to control scope, keep the workers separated, run verification commands, and refuse untested changes.

## Step 1 - Create the GitHub repository
Suggested name: `bit-mesra-web-modernization`.

Create it as a new repository under your GitHub account. Do not reuse an unrelated project. Do not add a giant generated application from a website builder.

## Step 2 - Add the architecture pack
Copy these files into the repo under `docs/`:
- master spec
- recon evidence
- Coder A playbook
- Coder B playbook
- owner runbook

Copy the five original recon files under:

```text
data/source/recon/2026-09-22/
```

Add a checksum file.

## Step 3 - First commit
Use a message similar to:

```text
docs: add architecture baseline and reconnaissance evidence
```

Do not start application code before this commit exists.

## Step 4 - Run both workers in parallel safely

Worker A branch:

```text
crawler/CRAWL-001-foundation
```

Worker B branch:

```text
web/WEB-001-foundation
```

Give Worker A only:
- `docs/MASTER_SPEC.md`
- `docs/AI_CODER_A_PLAYBOOK.md`
- the exact CRAWL-001 prompt

Give Worker B only:
- `docs/MASTER_SPEC.md`
- `docs/AI_CODER_B_PLAYBOOK.md`
- the exact WEB-001 prompt

They may run at the same time because they own different directories.

## Step 5 - What you demand back from each worker

Never accept "done" alone. Require:
- summary
- file list
- tests run
- exact test output
- assumptions
- known limitations

## Step 6 - Verification

For Coder A, you run the commands from its README/ticket. At Gate 1 this should include roughly:

```text
cd services/crawler
ruff check .
pytest
```

For Coder B:

```text
cd apps/web
pnpm install
pnpm lint
pnpm build
```

If a command fails, do not merge.

## Step 7 - Review before merge
Bring the diff or PR back to the high-reasoning reviewer. Do not ask the same low-reasoning worker to decide whether its own architecture is correct.

## Step 8 - Merge Gate 1 only when both lanes pass
Then create the next branches from updated `main` or `develop`, depending on the repo policy you adopt.

## Step 9 - Do not let the crawler loose immediately
Coder A must first finish mocked/fixture tests. The first live run is deliberately capped and slow. You should see the printed safety config before approving it.

## Step 10 - When the crawler inventory is ready
Stop frontend integration work temporarily and review:
- route families
- failures
- template-junk candidates
- external services
- document counts
- protected/login candidates

Only after that do we finalize the information architecture.

## When to ask for high-reasoning review
Ask before:
- adding a new dependency
- changing shared contracts
- changing URL normalization semantics
- changing crawler scope
- changing content model
- changing information architecture
- integrating authentication
- choosing a CMS
- touching BIT production systems

## What NOT to do
- Do not paste the same vague prompt into both coders.
- Do not allow both to edit the same branch.
- Do not let either coder rewrite official BIT content.
- Do not buy infrastructure before the prototype needs it.
- Do not scrape login-protected systems.
- Do not claim the prototype is official.
- Do not delete source evidence because a URL looks broken.

## Your immediate next action
1. Create the new repo.
2. Upload this architecture pack and recon evidence.
3. Make the docs/evidence baseline commit.
4. Start CRAWL-001 and WEB-001 in parallel.
5. Return with both outputs/PRs for review.

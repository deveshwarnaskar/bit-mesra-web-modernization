# BIT Mesra Public Web Modernization

Content-complete public website modernization prototype for BIT Mesra preserving official public information architecture, verifiable crawl provenance, and modern Next.js frontend presentation while keeping transactional systems separate.

## Architecture Documentation Baseline

The repository is initialized with the frozen architecture pack under `docs/`:
- [Master Specification](docs/BIT_MESRA_MODERNIZATION_MASTER_SPEC_v1.md) (`docs/MASTER_SPEC.md`)
- [Reconnaissance Evidence](docs/BIT_MESRA_RECON_EVIDENCE_2026-09-22.md)
- [AI Coder A Playbook (Crawler / Data)](docs/AI_CODER_A_CRAWLER_DATA_PLAYBOOK.md) (`docs/AI_CODER_A_PLAYBOOK.md`)
- [AI Coder B Playbook (Frontend / UI)](docs/AI_CODER_B_FRONTEND_PLAYBOOK.md) (`docs/AI_CODER_B_PLAYBOOK.md`)
- [Project Owner Runbook](docs/PROJECT_OWNER_RUNBOOK.md)

## Reconnaissance Evidence

Original crawl inputs and Screaming Frog exports dated 2026-09-22 are cataloged under:
`data/source/recon/2026-09-22/`
Integrity is cryptographically verified via `CHECKSUMS.sha256`.

## Governance Policy

Per the Project Owner Runbook, application code lanes run strictly on isolated branches:
- Worker A: `crawler/CRAWL-001-foundation`
- Worker B: `web/WEB-001-foundation`

# Shared Content Model Contracts (`packages/contracts`)

This package provides the canonical shared JSON Schema contracts for the BIT Mesra Public Web Modernization project.

## Purpose & Architecture

1. **Shared Source of Truth Across Web and Mobile**: This package defines the binding content contracts consumed both by crawler normalized-output extractors (`services/crawler`), web presentation adapters (`apps/web`), and the first-class Expo/React Native mobile application. Web and mobile applications use the exact same normalized content contracts and shared source of truth.
2. **Common Baseline Established in Gate 1 (CONTRACT-001)**: Foundational primitives in `schemas/v1/common.schema.json` define:
   - `verificationState`: Audit verification state (`automatic`, `human-reviewed`, `bit-verified`).
   - `contentStatus`: Publication lifecycle status (`current`, `archive`, `review`).
   - `sourceProvenance`: Mandatory 7-field audit provenance linking entities back to crawl snapshot evidence and SHA256 content hashes.
   - `baseEntity`: Common properties required across all institutional entities (`id`, `slug`, `entityType`, `title`, `provenance`, `status`, `tags`, `audienceIds`).
   - `contentSection`: Ordered structural section preserving source copy without truncation.
   - `sourceLink`: Outbound links and first-class document/asset references with visible labels and destinations.
   - `contentPayload`: Lossless content container preserving complete source copy, ordered sections, and links/documents.
3. **Core Entity Schemas Backed by Gate-3 Discovery Evidence (CONTRACT-002)**: Canonical entity schemas derived from the frozen Gate-3 discovery evidence (`/home/dev/bit-mesra-runtime/gate3-2026-09-26/`):
   - `campus` (`schemas/v1/campus.schema.json`): Institutional campuses (Mesra main campus and extension centers).
   - `department` (`schemas/v1/department.schema.json`): Academic departments with campus relations and leadership references.
   - `program` (`schemas/v1/program.schema.json`): Degree and academic programmes with department relations and curriculum details.
   - `person` (`schemas/v1/person.schema.json`): Faculty and staff profiles with department/campus relations, designations, qualifications, and complete biographies. (Faculty/staff are represented through the unified Person model with evidence-backed attributes; no separate speculative "faculty" entity is created).
   - `notice` (`schemas/v1/notice.schema.json`): Official circulars, academic notices, and notifications with document attachments, issue dates, and department/campus/program relations.
   - `event` (`schemas/v1/event.schema.json`): Institutional events, conferences, and academic dates with temporal bounds, venues, and descriptions.
   - `news` (`schemas/v1/news.schema.json`): Institutional news articles and announcements with publication dates and related entity links.
   - `document` (`schemas/v1/document.schema.json`): First-class public documents, circulars, and media files preserving original URLs, source page references, mime types, and byte sizes. Body HTML is not required for binary documents.
   - `generic-page` (`schemas/v1/generic-page.schema.json`): Safe lossless container for institutional pages not mapped to specialized entity models, preserving source copy, route families, and links.
4. **Lossless Content Invariant**: Full source copy is authoritative. For all content-bearing entities, complete normalized `bodyHtml` is mandatory. Summaries (`summary`) remain optional convenience metadata and are never the sole or authoritative content representation. Silent content shortening, truncation, and AI rewriting of official source text are strictly prohibited. No `maxLength` limits exist on full official-copy fields.
5. **Documents & Outbound Links First-Class**: All public document links and outbound external references discovered during ingestion are preserved as first-class items, ensuring no documents or public links disappear even if not mirrored locally.
6. **External Protected Boundary (ERP)**: The official ERP system (`https://erpportal.bitmesra.ac.in/`) is an external protected service, NOT an internal normalized content entity. Schemas prohibit authentication credentials, password fields, or login imitation. User interfaces link prominently to the external official portal.
7. **Upcoming CONTRACT-003**: CONTRACT-003 will separately define the normalized snapshot envelope, batch versioning, and collection packaging. Note: Extractor implementation (`services/crawler`) and real-content frontend integration are not yet implemented and remain gated by subsequent tickets.

## Package Structure

```text
packages/contracts/
├── package.json
├── manifest.json
├── README.md
├── fixtures/
│   ├── campus.json
│   ├── department.json
│   ├── document.json
│   ├── event.json
│   ├── generic-page.json
│   ├── news.json
│   ├── notice.json
│   ├── person.json
│   └── program.json
├── schemas/
│   └── v1/
│       ├── campus.schema.json
│       ├── common.schema.json
│       ├── department.schema.json
│       ├── document.schema.json
│       ├── event.schema.json
│       ├── generic-page.schema.json
│       ├── news.schema.json
│       ├── notice.schema.json
│       ├── person.schema.json
│       └── program.schema.json
└── scripts/
    └── validate.mjs
```

## Verification

Run the package validation suite using Node built-ins:

```bash
# From packages/contracts:
node scripts/validate.mjs
npm test
```

# Shared Content Model Contracts (`packages/contracts`)

This package provides the canonical shared JSON Schema contracts for the BIT Mesra Public Web Modernization project.

## Purpose & Architecture

1. **Shared Source of Truth Across Web and Mobile**: This package defines the binding content contracts consumed both by crawler export tooling (`services/crawler`), web presentation adapters (`apps/web`), and the first-class Expo/React Native mobile application. Web and mobile applications use the exact same normalized content contracts and shared source of truth. The identical normalized snapshot envelope is consumed unchanged across platforms; there is no reduced or mobile-specific subset.
2. **Common Baseline Established in Gate 1 (CONTRACT-001)**: Foundational primitives in `schemas/v1/common.schema.json` define:
   - `verificationState`: Audit verification state (`automatic`, `human-reviewed`, `bit-verified`).
   - `contentStatus`: Publication lifecycle status (`current`, `archive`, `review`).
   - `sourceProvenance`: Mandatory 7-field audit provenance linking entities back to crawl snapshot evidence and SHA256 content hashes.
   - `baseEntity`: Common properties required across all institutional entities (`id`, `slug`, `entityType`, `title`, `provenance`, `status`, `tags`, `audienceIds`).
   - `contentSection`: Ordered structural section preserving source copy without truncation.
   - `sourceLink`: Outbound links and first-class document/asset references with visible labels and destinations.
   - `contentPayload`: Lossless content container preserving complete source copy, ordered sections, and links/documents.
3. **Core Entity Schemas Backed by Gate-3 Discovery Evidence (CONTRACT-002)**: Authoritative, merged, and binding entity schemas derived from the frozen Gate-3 discovery evidence:
   - `campus` (`schemas/v1/campus.schema.json`): Institutional campuses (Mesra main campus and extension centers).
   - `department` (`schemas/v1/department.schema.json`): Academic departments with campus relations and leadership references.
   - `program` (`schemas/v1/program.schema.json`): Degree and academic programmes with department relations and curriculum details.
   - `person` (`schemas/v1/person.schema.json`): Faculty, leadership, and staff profiles with department/campus relations, designations, qualifications, and complete biographies. (Faculty/staff are represented through the unified Person model with evidence-backed attributes; no separate speculative "faculty" entity exists).
   - `notice` (`schemas/v1/notice.schema.json`): Official circulars, academic notices, and notifications with document attachments, issue dates, and department/campus/program relations.
   - `event` (`schemas/v1/event.schema.json`): Institutional events, conferences, and academic dates with temporal bounds, venues, and descriptions.
   - `news` (`schemas/v1/news.schema.json`): Institutional news articles and announcements with publication dates and related entity links.
   - `document` (`schemas/v1/document.schema.json`): First-class public documents, circulars, and media files preserving original URLs, source page references, mime types, and byte sizes. Body HTML is not required for binary documents.
   - `generic-page` (`schemas/v1/generic-page.schema.json`): Safe lossless container for institutional pages not mapped to specialized entity models, preserving source copy, route families, and links.
4. **GenericPage extraction fidelity correction (CONTRACT-002A)**: Before CRAWL-019, `generic-page` was additively aligned with the reviewed generic extractor requirements. `bodyHtml` remains the authoritative structured full copy, while required `plainText` preserves the complete normalized visible source text for text/parity use without editorial rewriting, summarization, or truncation. Optional `breadcrumbs` preserve source-order navigation evidence using visible labels plus optional resolved `url` and exact parsed `rawHref`. This contract correction does not implement CRAWL-019; it only makes the shared contract capable of representing its reviewed output.

5. **Achievement and Publication Entity Completeness (CONTRACT-002B)**: Gate-3 evidence (114 achievement routes, 208 publication routes) and the master normalized specification establish Achievement and Publication as first-class public content classes rather than aliases or subsets of News or GenericPage:
   - `achievement` (`schemas/v1/achievement.schema.json`): Preserves student, faculty, alumni, and institutional achievements, awards, nominations, and recognitions. Legacy detail pages may contain substantial published content copy or may legitimately be title-only with an empty legacy body; the schema preserves the complete sanitized detail fragment without inventing body copy. `sourceDateLabel` is an optional raw/source-derived label preserved only when evidence indicates it belongs to the achievement record rather than page-level sidebar chrome.
   - `publication` (`schemas/v1/publication.schema.json`): Represents an individual publication/citation record from category-grouped legacy lists (e.g. accordion sections). `bodyHtml` preserves the complete sanitized record fragment (typically the source `<li>`), and `citationText` preserves the complete whitespace-normalized visible citation text as the authoritative lossless fallback when the legacy source does not mark up an isolated work title. When source markup explicitly isolates fields, optional `authorsText` (e.g. first `<b>`), `yearLabel` (e.g. trailing `<b>` or status string like "Forthcoming"), and `categoryLabel` (source accordion heading) are preserved. Semicolon-splitting or guessing substrings is prohibited.
   - **Base Title Rule**: `baseEntity.title` remains required for every entity. For `publication`, an extractor should use a safely source-derived standalone work title if later evidence supports one; otherwise it may use the complete `citationText` as the display title rather than guessing a substring. Never editorially rewrite the citation.

6. **Normalized Public-Content Snapshot Envelope (CONTRACT-003)**: Canonical container schema (`schemas/v1/normalized-snapshot.schema.json`) that packages normalized public content into a single publication unit consumed unchanged by web and mobile:
   - `snapshotKind`: Fixed discriminator (`bit-mesra-public-content-snapshot`).
   - `snapshotVersion`: Publication/instance sequence number of the snapshot series (positive integer, minimum 1). Increases independently as new content snapshots are generated without changing the schema version.
   - `schemaVersion`: Contract family schema version required to interpret entity payloads. Corresponds to `manifest.contractVersion` (fixed to `1` for v1).
   - `generatedAt`: ISO 8601 UTC timestamp recording generation time. This is generation metadata, not a compatibility version.
   - `generator`: Execution provenance metadata (`id`, `version`) identifying the emitting crawler or export pipeline.
   - `sourceEvidence`: Dataset-level evidence linkage (`runId`, optional `evidenceManifestSha256`, optional `evidenceLabel`) connecting the snapshot instance to raw discovery evidence without hardcoding run paths into the schema or replacing individual entity provenance.
   - `compatibility`: Reader compatibility declaration (`contractVersion: 1`, `minimumReaderContractVersion: 1`). Readers must not silently accept snapshots requiring a newer contract version than they support.
   - `entities`: Completeness boundary container requiring all nine collection properties.
7. **The Nine Required Entity Collections & Completeness Boundary**:
   The `entities` container requires all nine collections:
   - `campuses`: Array of Campus entities ($ref `campus.schema.json`)
   - `departments`: Array of Department entities ($ref `department.schema.json`)
   - `programs`: Array of Program entities ($ref `program.schema.json`)
   - `people`: Array of Person entities ($ref `person.schema.json`)
   - `notices`: Array of Notice entities ($ref `notice.schema.json`)
   - `events`: Array of Event entities ($ref `event.schema.json`)
   - `news`: Array of News entities ($ref `news.schema.json`)
   - `documents`: Array of Document entities ($ref `document.schema.json`)
   - `genericPages`: Array of GenericPage entities ($ref `generic-page.schema.json`)

   **Rule**: Every collection is ALWAYS present even if empty (`[]`). A present empty array deterministically means "this snapshot contains zero entities of this type." Omitting a collection is forbidden because it is ambiguous and could silently drop an entire content class. No "other" bucket is permitted; generic content belongs in `genericPages`.
8. **Lossless Content Invariant & Mandatory Entity Provenance**:
   - The envelope does NOT replace entity provenance. Every entity references its CONTRACT-002 schema, inheriting mandatory 7-field `sourceProvenance` from `baseEntity`.
   - `sourceEvidence` provides dataset-level run identity only.
   - Full source copy is authoritative. Complete normalized `bodyHtml` is mandatory for content-bearing entities. Summaries (`summary`) remain optional convenience metadata and are never the sole or authoritative representation.
   - No `maxItems` limits on collections, no `maxLength` truncation limits on source text, and no alternate summary-only entity schemas.
9. **External Protected Boundary (ERP)**: The official ERP portal (`https://erpportal.bitmesra.ac.in/`) is an external protected service, NOT an internal normalized content entity or collection. Schemas strictly prohibit authentication credentials, password fields, or login imitation. User interfaces link prominently to the external official portal.
10. **Pipeline Roadmap & Sequencing**: CONTRACT-003 defines the envelope and compatibility contracts. It does NOT implement crawler extraction or snapshot exporter tooling. Extractor implementation begins in `CRAWL-018+`, route-specific extractors follow in `CRAWL-019+`, and snapshot emission occurs in `CRAWL-025`. Real normalized content does not yet exist in this repository.
11. **Normalized Public-Content Snapshot Envelope V2 & 11-Collection Compatibility (CONTRACT-003A)**:
    - **Snapshot v1 remains immutable**: `schemas/v1/normalized-snapshot.schema.json` and `fixtures/normalized-snapshot.json` remain unchanged as a 9-collection legacy-compatible snapshot schema.
    - **Snapshot v2 introduces 11 collections**: `schemas/v2/normalized-snapshot.schema.json` and `fixtures/normalized-snapshot-v2.json` introduce the v2 snapshot envelope supporting all 11 canonical entity collections (adding `achievements` and `publications`).
    - **Entity contracts remain v1**: Entity schemas are NOT cloned into `schemas/v2`. V2 snapshot items reference stable v1 entity schema URNs (`urn:bit-mesra-modernization:contracts:v1:*`).
    - **Manifest contractVersion remains 1**: `manifest.json` `contractVersion` remains `1` because all 11 entity schemas belong to the v1 entity contract family.
    - **SchemaVersion 2 versions the envelope**: `schemaVersion: 2` versions the snapshot envelope schema itself.
    - **Explicit compatibility separation**: The `compatibility` object explicitly separates entity contract reader version (`contractVersion: 1`, `minimumReaderContractVersion: 1`) from snapshot envelope reader version (`snapshotSchemaVersion: 2`, `minimumReaderSnapshotSchemaVersion: 2`). A v1-only snapshot reader MUST reject v2 rather than guessing.
    - **Downstream roadmap impact**: `CRAWL-024` extraction and dataset synthesis may now depend on normalized snapshot v2. `CRAWL-025` will later export the normalized dataset (not implemented in this ticket).
    - **Consumer contract rule**: Web and mobile clients must consume supported snapshot schema versions and reject unsupported newer versions.
    - **ERP Boundary preserved**: ERP remains external/protected and never appears as an entity collection.
    - **Lossless invariant preserved**: No content shortening, no `maxLength` limits, no `maxItems` collection bounds.

12. **Gate-5 Machine-Readable Migration Ledger Contract (CONTRACT-004)**: Canonical schema (`schemas/v1/migration-ledger.schema.json`) defining the machine-readable ledger ensuring every discovered in-scope legacy public URL eventually receives an explicit disposition before parity signoff:
    - **Exact Six Dispositions**: Every record must take exactly one of the six authoritative actions:
      - `MIGRATE`: Legacy source is represented by normalized content and intended new route mapping.
      - `REDIRECT`: Legacy URL should resolve to an explicitly reviewed target rather than render its own migrated page.
      - `ARCHIVE`: Content retained but explicitly treated as archival rather than current.
      - `EXTERNAL_SERVICE`: Legacy URL/service is represented as an external handoff, not copied authenticated/private functionality.
      - `BROKEN_LEGACY`: Legacy source is broken/dead evidence preserved for migration handling; never inferred deletion.
      - `REVIEW`: Disposition unresolved or requires human/editorial/technical decision.
    - **Canonical Review Queue Representation**: The `REVIEW` action IS the canonical review queue representation. There is no separate undocumented review-queue contract; `CRAWL-026` can treat all records with `action=REVIEW` as unresolved review items.
    - **No Silent Deletion**: Deletion is never inferred. Every discovered in-scope legacy page must eventually have one explicit disposition; no item disappears simply because it looks obsolete.
    - **Explicit Nullability Over Fabricated Data**: Fields without an assigned mapping (`entity_id`, `target_route`, `duplicate_group_id`, `review_notes`) are explicitly nullable. Null is used instead of fabricated entities, placeholder routes, fake duplicate groups, or filler notes.
    - **Source Evidence Linkage**: `sourceEvidence` (`runId`, `evidenceManifestSha256`, optional `evidenceLabel`) anchors the ledger URL population to frozen discovery evidence without replacing individual entity provenance.
    - **Normalized URL Uniqueness Invariant**: Exactly one canonical record per normalized in-scope legacy URL is a runtime and parity invariant. JSON Schema cannot enforce property-key uniqueness across array objects by itself; validator and parity tooling strictly enforce uniqueness.
    - **Neutral Review Status**: `review_status` uses neutral enum values (`NOT_REQUIRED`, `PENDING`, `REVIEWED`) without overstating workflow semantics (e.g. no APPROVED/REJECTED). When `action == REVIEW`, `review_status` must be `PENDING` or `REVIEWED` (never `NOT_REQUIRED`).
    - **Format Only, Not Real Decisions**: CONTRACT-004 defines structure only; it does not make real BIT migration decisions or include real BIT URLs.
    - **Downstream Roadmap Sequencing**: `CRAWL-026` is the next parity consumer and remains separate until this PR merges. Web, mobile, and dashboard applications may later consume reviewed ledger data, but this ticket implements no UI.

### Snapshot Compatibility & CONTRACT-003A Status

- **Snapshot v1** (`schemas/v1/normalized-snapshot.schema.json`, `fixtures/normalized-snapshot.json`): Remains immutable and requires exactly nine collections (`campuses`, `departments`, `programs`, `people`, `notices`, `events`, `news`, `documents`, `genericPages`).
- **Snapshot v2** (`schemas/v2/normalized-snapshot.schema.json`, `fixtures/normalized-snapshot-v2.json`): Adds `achievements` and `publications` to complete 11-collection coverage, referencing stable v1 entity URNs.
- **CONTRACT-003A IS COMPLETE**: `CRAWL-024` extraction output and `CRAWL-025` snapshot export are now unblocked to use snapshot v2 once merged.

## Package Structure

```text
packages/contracts/
├── package.json
├── manifest.json
├── README.md
├── fixtures/
│   ├── achievement.json
│   ├── campus.json
│   ├── department.json
│   ├── document.json
│   ├── event.json
│   ├── generic-page.json
│   ├── migration-ledger.json
│   ├── news.json
│   ├── normalized-snapshot-v2.json
│   ├── normalized-snapshot.json
│   ├── notice.json
│   ├── person.json
│   ├── program.json
│   └── publication.json
├── schemas/
│   └── v1/
│       ├── achievement.schema.json
│       ├── campus.schema.json
│       ├── common.schema.json
│       ├── department.schema.json
│       ├── document.schema.json
│       ├── event.schema.json
│       ├── generic-page.schema.json
│       ├── migration-ledger.schema.json
│       ├── news.schema.json
│       ├── normalized-snapshot.schema.json
│       ├── notice.schema.json
│       ├── person.schema.json
│       ├── program.schema.json
│       └── publication.schema.json
│   └── v2/
│       └── normalized-snapshot.schema.json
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

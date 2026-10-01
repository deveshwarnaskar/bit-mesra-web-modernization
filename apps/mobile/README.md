# BIT Mesra Modernization — Mobile Prototype

MOB-010 connects the mobile prototype to the reviewed normalized BIT Mesra public-content snapshot while preserving the public-only security boundary.

## Status

- **Milestone**: MOB-010 Real Normalized Snapshot Adapter & Content Parity (Gate 6)
- **Framework**: Expo SDK 57 (React Native 0.86, React 19)
- **Routing**: Expo Router (`expo-router/entry`, file-based Stack routing in `app/`)
- **Type Safety**: Strict TypeScript (`strict: true`) with 100% readonly typed entity models and zero `any` escapes
- **Contract Alignment**: V2 11-collection normalized snapshot contract (`campuses`, `departments`, `programs`, `people`, `notices`, `events`, `news`, `achievements`, `publications`, `documents`, `genericPages`)
- **Directory Data Flow**: 100% repository-driven public directory (`DirectoryViewModel` via `createDirectoryViewModel(repository)`). Driven by shared `PersonEntity` contract.
- **Source Copy Fidelity**: Full source-copy fidelity using deterministic text-only helper (`convertSourceHtmlToCopyText`). No truncation, no `numberOfLines`, no Read-more collapse. Complete `sourceCopyText` visible in `PersonDetail`.
- **Relationship Resolution**: Department and campus relations (`resolvePersonDepartments`, `resolvePersonCampuses`) resolved dynamically and purely through `repository.getById`. Unresolved IDs omitted cleanly without inventing labels or mutating repository state.
- **Remote Image Policy**: `profileImageUrl` is preserved as metadata only and is not remotely fetched or rendered yet, pending reviewed asset/network policy.
- **Public-Only Boundary**: Strictly public institutional directory/profile surface. Zero private staff/student account systems, credentials, or logins.
- **Official ERP Handoff**: Unchanged (`https://erpportal.bitmesra.ac.in/`) via `expo-linking`. Zero credentials, fake auth, WebViews, scraping, or SSO claims.
- **Public Routes**: Approved public route registry remains unchanged (`PUBLIC_ROUTES` retains 12 approved paths). `/directory` handles card selection and detail rendering cleanly in-screen without adding extra route files.
- **Linting**: ESLint flat config with 0 warnings allowed
- **Testing**: 163 deterministic mobile regression tests, including 13 focused real-snapshot checks
- **Real Snapshot**: 3,883 normalized public entities across all 11 contract collections, pinned to source snapshot SHA-256 `77ddf8792d68ed1ca78460fbb88b3bbdac66b73ec4eef551a9504f36f78d574b`
- **Compatibility**: Expo Go compatible (no custom native code requirements)

## Shared Contract Alignment & Repository Architecture

The mobile app accesses public content through the abstract [`MobileContentRepository`](src/content/repository.ts) interface. Mobile and web share the exact same canonical JSON schema specifications (`packages/contracts/schemas/v2/normalized-snapshot.schema.json` and `v1/*.schema.json`).

### 11-Collection Completeness Boundary

| Collection Name | Discriminator | Canonical Interface | Required Fields |
| :--- | :--- | :--- | :--- |
| `campuses` | `campus` | `CampusEntity` | `bodyHtml`, `contentSections`, `sourceLinks` |
| `departments` | `department` | `DepartmentEntity` | `bodyHtml`, `contentSections`, `sourceLinks` |
| `programs` | `program` | `ProgramEntity` | `bodyHtml`, `contentSections`, `sourceLinks` |
| `people` | `person` | `PersonEntity` | `bodyHtml`, `contentSections`, `sourceLinks` |
| `notices` | `notice` | `NoticeEntity` | `bodyHtml`, `contentSections`, `sourceLinks` |
| `events` | `event` | `EventEntity` | `bodyHtml`, `contentSections`, `sourceLinks` |
| `news` | `news` | `NewsEntity` | `bodyHtml`, `contentSections`, `sourceLinks` |
| `achievements` | `achievement` | `AchievementEntity` | `bodyHtml`, `contentSections`, `sourceLinks` |
| `publications` | `publication` | `PublicationEntity` | `bodyHtml`, `citationText`, `contentSections`, `sourceLinks` |
| `documents` | `document` | `DocumentEntity` | `originalUrl` |
| `genericPages` | `generic-page` | `GenericPageEntity` | `bodyHtml`, `plainText`, `contentSections`, `sourceLinks` |

### Real Snapshot Adapter (MOB-010)

Production routes now use `RealSnapshotContentRepository`, while the synthetic fixture adapter remains available only for bounded unit tests. The real snapshot is split by collection and validated against pinned metadata, source evidence, collection counts, globally unique IDs, entity discriminators, and provenance SHA-256 values.

A lossless mobile projection removes duplicated `contentSections.bodyHtml` copies when they exactly concatenate to the entity `bodyHtml`. Section bodies are reconstructed lazily at runtime, and a compact search index lets Search operate across all 3,883 entities without loading every full HTML body. The verified Android export currently produces a 167 MB Hermes bundle; reducing that embedded-data footprint is an explicit MOB-011 performance task, not hidden as release-ready.

## ERP Security & External Boundary

Official BIT Mesra ERP is strictly an external protected service.
The mobile app provides a dedicated external handoff:
- Official URL configured in `src/config/externalLinks.ts`: `https://erpportal.bitmesra.ac.in/`
- Opens via device system browser (`expo-linking`)
- No credential collection forms or password inputs
- No fake login screens or auth scraping logic
- No WebViews or browser wrappers
- No background HTTP/fetch client calls

## Prototype & Content Boundary

The mobile application remains explicitly **unofficial**, but its production public-information routes now use the reviewed normalized BIT Mesra public snapshot. Synthetic fixtures remain in the repository only for isolated contract/unit tests. No private ERP, student-account, staff-account, credential, or authenticated data is bundled into the application.

## Public Information Surfaces (MOB-008)

The public surfaces introduced through MOB-008 now render the reviewed real normalized snapshot through `MobileContentRepository`:
- **Research**: Presents `researchPage` generic content, scholarly achievements, publications (with complete `citationText`, authors, year, and category), and active researchers with research areas.
- **Campuses & Contacts**: Presents repository campuses with complete source-copy details, full address/location components, affiliations (department, program, and notice counts), and official public contact channels (address, email, phone, website) surfaced via `PublicContactPanel`. This serves as the public contact information surface without adding a `/contact` route.
- **Admissions**: Displays the `admissionsPage` generic content, admission procedures, eligibility criteria, and resolved public documents/source links.
- **Placements**: Displays the `placementsPage` generic content, recruitment records, internship statistics, and source links.
- **Campus Life**: Displays the `campusLifePage` generic content, student residential facilities, amenities, athletic clubs, and student societies.

### Content Fidelity and Safety Guarantees
- **Full Source Copy Preservation**: Complete `sourceCopyText` is preserved with no truncation, no clipping, and no `numberOfLines` limits.
- **Source-backed production content**: About, academics, directory, notices, news/events, research, admissions, placements, campus life, campuses, and search are now driven by the reviewed real normalized snapshot. Synthetic fixtures remain test-only.
- **ERP & Link Safety**: The official ERP portal configuration remains an external protected handoff (`https://erpportal.bitmesra.ac.in/`) via device system browser (`expo-linking`). No WebViews, credentials, passwords, or authenticated ERP scraping exist in the mobile app. Public links delegate to `openPublicUrl`.
- **Approved Routes**: The canonical public route list remains exactly 12 routes; no `/contact` route added.
- **MOB-009 Complete**: Repository-wide search, bounded search-result cache, approved-route deep-link parsing, query deep-link support, and offline-aware content states are implemented without adding private/authenticated functionality.
- **MOB-010 Complete**: Real normalized-snapshot adapter, lossless mobile projection, compact search index, legacy-to-modern public-page mapping, and production route migration are implemented.
- **Future Work**: MOB-011 (accessibility/performance/security hardening, including reducing the current large embedded Android bundle) and MOB-012 (Android release candidate) remain.

## Search, Safe Deep Links, and Offline Behavior (MOB-009)

- Search indexes all 11 shared-contract entity collections through `MobileContentRepository`.
- Search ranking is deterministic, token-aware, and category-filterable.
- Search results route only to the existing 12 approved public screens.
- The custom `bitmesra-modernization://` scheme is accepted only for approved public routes; arbitrary web URLs and private/protected routes are rejected by the safe parser.
- `/search?q=...` query links initialize the search field for direct public-content discovery.
- A bounded in-memory LRU cache keeps recent derived search results available without storing account data.
- Runtime state distinguishes ready, loading, error, offline-with-cache, and offline-without-cache behavior.
- No general HTTP client, WebView, password flow, or authenticated ERP integration was introduced.

## Local Verification

Run the full bounded verification sequence:

```bash
cd apps/mobile
pnpm install --frozen-lockfile
pnpm lint
pnpm typecheck
pnpm test
pnpm test:updates
pnpm test:content
pnpm config:check
pnpm test:real-snapshot
rm -rf /tmp/bit-mesra-mobile-mob010-export
pnpm exec expo export --platform android --output-dir /tmp/bit-mesra-mobile-mob010-export
```

## Running the Application

To start the Expo development server:

```bash
pnpm start
```

Or with a clean cache:

```bash
pnpm start:clear
```

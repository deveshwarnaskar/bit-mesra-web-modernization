# BIT Mesra Modernization — Mobile Prototype

MOB-011 completes mobile quality hardening for the real-data prototype: the reviewed public snapshot remains complete while its Android footprint is compressed/lazy-loaded, crash handling is bounded, external links are guarded, and the public-only/ERP security boundary remains unchanged.

## Expo Go across different networks

From WSL, run `pnpm start:cloudflare` in `apps/mobile`. The command starts Expo and prints an `exps://` address to enter in Expo Go. Keep that terminal open while testing; Ctrl+C stops the server and tunnel. The first run downloads the Cloudflare tunnel binary to `~/.local/bin`.

This fallback is useful when Expo's ngrok tunnel refuses a session. The tunnel URL changes each run. In development, Expo Router loads secondary screens on demand so the initial Android bundle is much smaller; production Android exports still include the full public snapshot.

## Status

- **Milestone**: MOB-011 Mobile Quality & Performance Hardening (Gate 6)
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
- **Testing**: 170 deterministic mobile regression tests, including 14 focused real-snapshot/compression checks and 6 focused release-quality checks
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

A lossless mobile projection removes duplicated `contentSections.bodyHtml` copies when they exactly concatenate to the entity `bodyHtml`. Section bodies are reconstructed lazily at runtime, and a compact search index lets Search operate across all 3,883 entities without loading every full HTML body.

### Release-footprint hardening (MOB-011)

The generated public snapshot is now stored as deterministic gzip-compressed, base64-encoded TypeScript chunks. `RealSnapshotContentRepository` inflates only the requested collection (or search index) on first access using the small pure-JavaScript `fflate` runtime. This keeps the synchronous repository API and preserves every validated public entity while avoiding compilation of ~98 MB of raw JSON strings into Hermes bytecode.

- Logical projected collection data: 94,743,392 bytes
- Gzip-compressed collection data: 22,645,480 bytes
- Base64-encoded collection modules: 30,193,996 bytes
- Search index: 8,282,990 logical bytes → 1,897,239 gzip bytes → 2,529,652 encoded bytes
- Verified final Android Hermes bundle: **35,851,568 bytes (~34.2 MiB; Expo reports 36 MB)**, down from the MOB-010 baseline of ~167 MB
- Entity count, source snapshot SHA-256, provenance checks, session-identifier sanitization, and public-route behavior remain unchanged

### Dependency and privacy review (MOB-011)

- `pnpm audit --prod --audit-level high` passes with **0 high/critical findings**.
- The full production audit still reports two **moderate** transitive Expo-tooling advisories: `uuid@7.0.3` through `xcode/@expo/config-plugins`, and `decode-uri-component@0.2.2` through `query-string/expo-router`. MOB-011 does not force unsupported transitive major-version overrides; these remain explicitly visible for MOB-012/release review.
- `app.json` requests no protected-device permissions, no analytics/telemetry SDK is installed, and no persistent account/token store is included.
- Public URL handoffs accept only `https:`, `http:`, `mailto:`, and `tel:` schemes; executable/relative schemes are rejected without throwing.
- A root `AppErrorBoundary` provides an accessible crash fallback without exposing stack/error details or account information.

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
- **MOB-011 Complete**: Deterministic compression/lazy inflation reduces the verified Android Hermes bundle from ~167 MB to 35,851,568 bytes; crash-safe rendering, guarded external links, accessible ERP failure handling, permission/privacy checks, and dependency review are also implemented while preserving all 3,883 public entities.
- **Future Work**: MOB-012 only — Expo Go/development-build validation and a testable Android release candidate.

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
pnpm test:quality
pnpm audit --prod --audit-level high
rm -rf /tmp/bit-mesra-mobile-mob011-export
pnpm exec expo export --platform android --output-dir /tmp/bit-mesra-mobile-mob011-export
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

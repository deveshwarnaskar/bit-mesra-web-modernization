# BIT Mesra Modernization — Mobile Prototype

MOB-006 establishes a first-class mobile public people and directory experience for the shared `PersonEntity` contract, using only `MobileContentRepository` data.

## Status

- **Milestone**: MOB-009 Search / Deep Links / Offline States (Gate 6)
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
- **Testing**: Bounded deterministic test suite (`tests/foundation.test.mjs`, `tests/navigation.test.mjs`, `tests/content-repository.test.mjs`, `tests/home.test.mjs`, `tests/academics.test.mjs`, `tests/directory.test.mjs`)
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

### Future Adapter Replacement (MOB-010)

The directory views consume content strictly via `createDirectoryViewModel(repository)`. Currently powered by `FixtureContentRepository`.
Later in MOB-010, swapping the repository adapter for real normalized snapshot files will update the directory views automatically without modifying UI components.

## ERP Security & External Boundary

Official BIT Mesra ERP is strictly an external protected service.
The mobile app provides a dedicated external handoff:
- Official URL configured in `src/config/externalLinks.ts`: `https://erpportal.bitmesra.ac.in/`
- Opens via device system browser (`expo-linking`)
- No credential collection forms or password inputs
- No fake login screens or auth scraping logic
- No WebViews or browser wrappers
- No background HTTP/fetch client calls

## Synthetic Content Limitation

The mobile prototype is explicitly **unofficial**. All fixture entity names, dates, and URLs are synthetic architectural placeholders (`https://synthetic.bitmesra.test`). No claim is made that real normalized snapshot content is integrated.

## Public Information Surfaces (MOB-008)

MOB-008 completes the remaining Gate-4 fixture-driven mobile public surfaces backed only by `MobileContentRepository` and the shared contract-aligned snapshot:
- **Research**: Presents `researchPage` generic content, scholarly achievements, publications (with complete `citationText`, authors, year, and category), and active researchers with research areas.
- **Campuses & Contacts**: Presents repository campuses with complete source-copy details, full address/location components, affiliations (department, program, and notice counts), and official public contact channels (address, email, phone, website) surfaced via `PublicContactPanel`. This serves as the public contact information surface without adding a `/contact` route.
- **Admissions**: Displays the `admissionsPage` generic content, admission procedures, eligibility criteria, and resolved public documents/source links.
- **Placements**: Displays the `placementsPage` generic content, recruitment records, internship statistics, and source links.
- **Campus Life**: Displays the `campusLifePage` generic content, student residential facilities, amenities, athletic clubs, and student societies.

### Content Fidelity and Safety Guarantees
- **Full Source Copy Preservation**: Complete `sourceCopyText` is preserved with no truncation, no clipping, and no `numberOfLines` limits.
- **Synthetic Only**: All newly added GenericPages and entities use synthetic URLs (`https://synthetic.bitmesra.test`) and synthetic claims. Real BIT content integration and parity remain deferred.
- **ERP & Link Safety**: The official ERP portal configuration remains an external protected handoff (`https://erpportal.bitmesra.ac.in/`) via device system browser (`expo-linking`). No WebViews, credentials, passwords, or authenticated ERP scraping exist in the mobile app. Public links delegate to `openPublicUrl`.
- **Approved Routes**: The canonical public route list remains exactly 12 routes; no `/contact` route added.
- **MOB-009 Complete**: Repository-wide search, bounded search-result cache, approved-route deep-link parsing, query deep-link support, and offline-aware content states are implemented without adding private/authenticated functionality.
- **Future Work**: MOB-010 (real normalized-snapshot adapter and content parity), MOB-011 (quality hardening), and MOB-012 (Android release candidate) remain.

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
rm -rf /tmp/bit-mesra-mobile-mob007-export
pnpm exec expo export --platform android --output-dir /tmp/bit-mesra-mobile-mob007-export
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

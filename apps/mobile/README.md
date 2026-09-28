# BIT Mesra Modernization — Mobile Prototype

MOB-006 establishes a first-class mobile public people and directory experience for the shared `PersonEntity` contract, using only `MobileContentRepository` data.

## Status

- **Milestone**: MOB-006 Public People / Directory Views (Gate 4)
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

**Next Milestone**: MOB-008



## Public Updates and Documents (MOB-007)

MOB-007 replaces the notices and news-events route shells with fixture-driven
public-information views backed only by MobileContentRepository and the shared
contract-aligned snapshot.

- The notices route presents repository notices with complete source-copy details,
  source-backed metadata, preserved relationships, related public documents,
  source links, and provenance counts.
- The news-events route provides accessible News, Events, and Documents tabs
  without adding new public route paths.
- Notice, news, and event detail views render the complete body-derived source
  copy without truncation or editorial rewriting.
- Public document details preserve original URL, filename, MIME type, byte size,
  published date, digest, archive status, related entity IDs, source page URLs,
  optional source copy, source links, tags, audiences, and provenance counts.
- Public files and source URLs use an explicit user-initiated external browser or
  system handoff through expo-linking; no WebView, remote content fetch,
  credential collection, or authenticated integration is introduced.
- Relationship helpers preserve source order and keep unresolved IDs visible
  instead of silently dropping them.
- The existing official ERP handoff and 12-path public route registry remain
  unchanged.
- Content is still synthetic fixture data. The real normalized-snapshot adapter
  and parity checks remain deferred to MOB-010.

MOB-007 does not implement MOB-008 and does not complete Gate 4.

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

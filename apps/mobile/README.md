# BIT Mesra Modernization — Mobile Prototype

MOB-005 establishes a fixture-driven repository-backed academics catalog and detail view for departments and degree programmes, powered by the `MobileContentRepository`.

## Status

- **Milestone**: MOB-005 Fixture-Driven Academics, Department, and Programme Views (Gate 4)
- **Framework**: Expo SDK 57 (React Native 0.86, React 19)
- **Routing**: Expo Router (`expo-router/entry`, file-based Stack routing in `app/`)
- **Type Safety**: Strict TypeScript (`strict: true`) with 100% readonly typed entity models and zero `any` escapes
- **Contract Alignment**: V2 11-collection normalized snapshot contract (`campuses`, `departments`, `programs`, `people`, `notices`, `events`, `news`, `achievements`, `publications`, `documents`, `genericPages`)
- **Academics Data Flow**: 100% repository-driven presentation model (`AcademicCatalogViewModel` via `createAcademicCatalogViewModel(repository)`). No hardcoded synthetic institutional entity facts in academics JSX/components.
- **Source Copy Presentation**: Deterministic text-only helper (`convertSourceHtmlToCopyText`) converts `bodyHtml` into readable plain text for presentation. `bodyHtml` remains authoritative. No WebViews, DOM evaluation, or truncation in full detail views.
- **Relationship Resolution**: Department-to-programme and programme-to-department relationships are resolved dynamically and purely through `repository.getById`. Unresolved or missing IDs are omitted.
- **Official ERP Handoff**: Remains external and unchanged (`https://erpportal.bitmesra.ac.in/`) via `expo-linking`. Zero credentials, fake auth, WebViews, scraping, or SSO claims.
- **Public Routes**: Approved public route registry remains unchanged. `/academics` provides in-screen catalog/detail interaction without adding new routes.
- **Linting**: ESLint flat config with 0 warnings allowed
- **Testing**: Bounded deterministic test suite (`tests/foundation.test.mjs`, `tests/navigation.test.mjs`, `tests/content-repository.test.mjs`, `tests/home.test.mjs`, `tests/academics.test.mjs`)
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

The academics catalog consumes content strictly via `createAcademicCatalogViewModel(repository)`. Currently powered by `FixtureContentRepository`.
Later in MOB-010, swapping the repository adapter for real normalized snapshot files will update the academics views automatically without modifying UI components.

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

**Next Milestone**: MOB-006 is next.

## Local Verification

Run the full bounded verification sequence:

```bash
cd apps/mobile
pnpm install --frozen-lockfile
pnpm lint
pnpm typecheck
pnpm test
pnpm test:content
pnpm config:check
rm -rf /tmp/bit-mesra-mobile-mob005-export
pnpm exec expo export --platform android --output-dir /tmp/bit-mesra-mobile-mob005-export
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

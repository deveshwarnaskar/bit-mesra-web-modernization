# BIT Mesra Modernization — Mobile Prototype

MOB-004 establishes a fixture-driven mobile home experience powered by the `MobileContentRepository` with a prominent, safe external handoff to the official BIT Mesra ERP portal.

## Status

- **Milestone**: MOB-004 Fixture-Driven Mobile Home + Prominent Official ERP Handoff (Gate 4)
- **Framework**: Expo SDK 57 (React Native 0.86, React 19)
- **Routing**: Expo Router (`expo-router/entry`, file-based Stack routing in `app/`)
- **Type Safety**: Strict TypeScript (`strict: true`) with 100% readonly typed entity models and zero `any` escapes
- **Contract Alignment**: V2 11-collection normalized snapshot contract (`campuses`, `departments`, `programs`, `people`, `notices`, `events`, `news`, `achievements`, `publications`, `documents`, `genericPages`)
- **Home Data Flow**: 100% repository-driven presentation model (`HomeViewModel` via `createHomeViewModel(repository)`). No hardcoded synthetic institutional entity facts in home JSX.
- **Official ERP Handoff**: Prominent external CTA linking to `https://erpportal.bitmesra.ac.in/` using `expo-linking`. Zero credentials, fake auth, WebViews, scraping, or SSO claims.
- **Public Routes**: All 10 public route shells remain accessible alongside featured content spotlight sections and quick navigation shortcuts.
- **Linting**: ESLint flat config with 0 warnings allowed
- **Testing**: Deterministic Node test suite (`tests/foundation.test.mjs`, `tests/navigation.test.mjs`, `tests/content-repository.test.mjs`, `tests/home.test.mjs`)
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

The home screen consumes content strictly via `createHomeViewModel(repository)`. Currently powered by `FixtureContentRepository`.
Later in MOB-010, swapping the repository adapter for real normalized snapshot files will update the home screen automatically without modifying UI components.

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

The mobile prototype is explicitly **unofficial**. All fixture entity names, dates, and URLs are synthetic architectural placeholders (`https://synthetic.bitmesra.test`). Real normalized snapshot integration arrives at MOB-010.

**Next Milestone (MOB-005)**: Academic & Department Catalog.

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
rm -rf /tmp/bit-mesra-mobile-mob004-export
pnpm exec expo export --platform android --output-dir /tmp/bit-mesra-mobile-mob004-export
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

# BIT Mesra Modernization — Mobile Prototype

MOB-003 establishes the mobile app's typed content repository and adapter boundary aligned to the reviewed shared JSON Schemas (v1 entity contracts and v2 normalized snapshot envelope).

## Status

- **Milestone**: MOB-003 Fixture Content Repository / Contract Adapter (Gate 4)
- **Framework**: Expo SDK 57 (React Native 0.86, React 19)
- **Routing**: Expo Router (`expo-router/entry`, file-based Stack routing in `app/`)
- **Type Safety**: Strict TypeScript (`strict: true`) with 100% readonly typed entity models and zero `any` escapes
- **Contract Alignment**: V2 11-collection normalized snapshot contract (`campuses`, `departments`, `programs`, `people`, `notices`, `events`, `news`, `achievements`, `publications`, `documents`, `genericPages`)
- **Linting**: ESLint flat config with 0 warnings allowed
- **Testing**: Deterministic Node test suite (`tests/foundation.test.mjs`, `tests/navigation.test.mjs`, `tests/content-repository.test.mjs`)
- **Compatibility**: Expo Go compatible (no custom native code requirements)
- **Security Boundary**: ERP is NOT a content entity/collection. Official ERP remains external/protected (`https://erpportal.bitmesra.ac.in/`). Later UI will surface prominent external links with no credential collection, fake logins, scraping, SSO claims, or authenticated WebViews.
- **Content Mode**: Synthetic fixture-only infrastructure (`https://synthetic.bitmesra.test`); no real institutional facts copied into mobile fixtures.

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

This ticket introduces [`FixtureContentRepository`](src/content/repository.ts) powered by a synthetic snapshot [`SYNTHETIC_NORMALIZED_SNAPSHOT_V2`](src/content/fixtureSnapshot.ts).
MOB-004 through MOB-008 screens will consume typed content via this repository. Later, MOB-010 can swap the fixture adapter for a normalized snapshot file loader without modifying any UI consumers.

## ERP Security & External Boundary

Official BIT Mesra ERP is strictly an external protected service. ERP data is NOT part of public content schemas or collections.
The mobile app will later provide an external deep link to `https://erpportal.bitmesra.ac.in/`. The app contains:
- No credential collection forms or password inputs
- No fake login screens or auth scraping logic
- No WebViews or browser wrappers
- No background HTTP/fetch client calls

## Synthetic Content Limitation

The mobile prototype is explicitly **unofficial**. All fixture entity names, dates, and URLs are synthetic architectural placeholders (`https://synthetic.bitmesra.test`). Verified public institutional facts will be supplied in later stages; there is no independent mobile web crawler and no unverified data claims.

**Next Milestone (MOB-004)**: Fixture-driven mobile home screen.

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
rm -rf /tmp/bit-mesra-mobile-mob003-export
pnpm exec expo export --platform android --output-dir /tmp/bit-mesra-mobile-mob003-export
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

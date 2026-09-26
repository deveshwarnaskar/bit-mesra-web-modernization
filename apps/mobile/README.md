# BIT Mesra Modernization — Mobile Prototype

MOB-002 establishes the Expo Router file-based navigation shell, accessible screen architecture, and public route map for the public-information modernization mobile application.

## Status

- **Milestone**: MOB-002 Public Navigation Shell (Gate 3)
- **Framework**: Expo SDK 57 (React Native 0.86, React 19)
- **Routing**: Expo Router (`expo-router/entry`, file-based Stack routing in `app/`)
- **Type Safety**: Strict TypeScript (`strict: true`)
- **Linting**: ESLint flat config with 0 warnings allowed
- **Testing**: Deterministic Node test suite (`tests/foundation.test.mjs`, `tests/navigation.test.mjs`)
- **Compatibility**: Expo Go compatible (no custom native code requirements)
- **Security Boundary**: No private student or staff systems (ERP, grades, credentials) included
- **Content Mode**: Synthetic fixture / architectural route shells only; no real institutional facts claimed

## Route Map

The mobile prototype implements the following 12 public information route shells:

| Path | Screen Title | Category / Focus |
| :--- | :--- | :--- |
| `/` | BIT Mesra Modernization | Home / Overview & Navigation Directory |
| `/about` | About | Institutional governance, heritage, and history |
| `/admissions` | Admissions | Prospective student pathways and enrollment |
| `/academics` | Academics | Academic departments, faculties, and curricula |
| `/research` | Research | Research domains, publications, and centers |
| `/campus-life` | Campus Life | Campus housing, student facilities, and culture |
| `/placements` | Placements | Corporate recruitment and career services |
| `/news-events` | News & Events | Academic calendar, symposiums, and notices |
| `/campuses` | Campuses | Main campus and extension center directory |
| `/notices` | Notices | Official administrative notices and disclosures |
| `/search` | Search | Institutional directory and program lookup |
| `/directory` | Directory | Faculty contact and department office registry |
| `+not-found` | Page Not Found | Error fallback with link returning home |

All route screens are built on the reusable [`PublicRouteShell`](src/components/PublicRouteShell.tsx) component, enforcing accessibility standards (`accessibilityRole="header"`, `accessibilityRole="link"`), minimum 44pt touch targets, and WCAG AA color contrast.

## Synthetic Content Limitation

The mobile prototype is explicitly **unofficial**. All route descriptions and labels are synthetic architectural placeholders. Verified public institutional facts will be supplied through shared contracts; there is no independent mobile web scraper and no unverified data claims.

**Next Milestone (MOB-003)**: Will integrate the shared `FixtureContentRepository` adapter into the mobile application to supply structured fixture data to public route screens.

## Local Verification

Run the full bounded verification sequence:

```bash
pnpm install --frozen-lockfile
pnpm lint
pnpm typecheck
pnpm test
pnpm config:check
rm -rf /tmp/bit-mesra-mobile-mob002-export
pnpm exec expo export --platform android --output-dir /tmp/bit-mesra-mobile-mob002-export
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

Scan the terminal QR code using **Expo Go** (Android / iOS) on the same local network to interact with the prototype navigation shell.

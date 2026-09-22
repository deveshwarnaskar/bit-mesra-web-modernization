# BIT Mesra Public Web Modernization — Web Application Foundation

This package (`apps/web`) contains the Next.js App Router public website modernization prototype for BIT Mesra, upgraded to the supported Next.js 16 Active LTS baseline.

## Prerequisites

- **Node.js**: >= 20.9.0 (tested on Node v20.20.2 LTS; minimum supported engine: `>=20.9.0`)
- **pnpm**: >= 10.x (declared packageManager: `pnpm@10.34.5`)

## Setup & Development

From within `apps/web`:

```bash
# Install dependencies and update lockfile
pnpm install

# Start development server
pnpm dev

# Run ESLint validation (native flat config)
pnpm lint

# Run strict TypeScript check
pnpm typecheck

# Run automated tests
pnpm test

# Build production bundle
pnpm build

# Start production server
pnpm start
```

## Public Route Structure (WEB-002)

Top-level architectural route shells established with neutral prototype metadata and the reusable `<RouteShell />` presentation component:

- `/` — Modernization prototype homepage shell
- `/about` — Institutional information shell
- `/admissions` — Admissions information shell
- `/academics` — Academic information shell
- `/research` — Research information shell
- `/campus-life` — Campus-life information shell
- `/placements` — Placement and career-services shell
- `/notices` — Notices and announcements shell
- `/events` — Event information shell
- `/campuses` — Campus information shell
- `/faculty` — Faculty information shell
- `/search` — Site search boundary shell

## Architectural Rules

1. **Server Components by Default**: All layout and page components render on the server. The `"use client"` directive is restricted to interactive controls requiring browser events.
2. **No Hard-Coded Institutional Facts**: Institutional claims, faculty lists, course syllabi, and administrative data are never hard-coded into JSX. Content is served through the `ContentRepository` contract.
3. **No Authentication or Fake Logins**: The prototype covers public web information architecture only. ERP, student, and staff transactional systems remain protected external services.
4. **No Component Framework Overkill**: Core styling is handled cleanly via native semantic HTML and Tailwind CSS without heavy external UI component suites.
5. **Accessibility from Foundation**: Every page incorporates semantic landmarks (`<header>`, `<main id="main-content">`, `<footer>`), skip-to-main-content navigation, and valid document structure targeting WCAG 2.2 AA.

## Content Access Architecture (WEB-003)

- **ContentRepository Contract**: Frontend components and pages must obtain all institutional data exclusively via the `ContentRepository` abstraction (`lib/content/repository.ts`).
- **Direct Data Imports Forbidden**: Direct JSON imports, file-system reads, and raw scraping logic inside presentation components are strictly forbidden.
- **Contract-Only Baseline**: WEB-003 defines the interface and typed entity models only. No fixture data, snapshot adapter, or CMS integration is implemented in this milestone.
- **Pluggable Adapters**: WEB-004 will supply an in-memory fixture adapter for development; future crawler-derived normalized snapshots (`SnapshotContentRepository`) and authorized institute APIs (`BitCmsContentRepository`) will implement this identical contract without requiring UI refactoring.

## Synthetic Fixture Adapter (WEB-004)

- **In-Memory Synthetic Fixtures**: `FixtureContentRepository` (`lib/content/fixtures/fixture-repository.ts`) implements the full `ContentRepository` contract using deterministic in-memory synthetic data.
- **Not Institutional Content**: All fixture data is unmistakably synthetic (e.g., "Fixture Campus Alpha", `https://fixture.invalid`). It contains no real BIT Mesra faculty, programmes, notices, or claims.
- **Frontend Development & Testing Only**: The fixture adapter exists solely so subsequent frontend UI components, layouts, and tests can be developed before crawler-derived normalized data is ready.
- **Route Shells Uncoupled**: Existing route shells do not consume fixtures yet; presentation wiring will occur in dedicated UI milestone tickets.
- **Future Snapshot & API Migration**: In later milestones, `SnapshotContentRepository` will replace fixture data for real prototype content derived from crawler snapshots, and future authorized `BitCmsContentRepository` may connect to an approved BIT API/CMS without changing component contracts.

## Accessible Design Tokens (WEB-005)

- **Brand-Neutral Semantic Token System**: `app/globals.css` serves as the single source of truth for semantic design tokens (colors, typography scale, spacing, radii, elevation, focus rings, and layout container widths).
- **Prototype Design Baseline**: Token values are professional, accessible defaults targeting WCAG 2.2 AA contrast ratios; they do not claim to represent official BIT Mesra branding.
- **Semantic Consumption**: Future layout primitives and UI components must consume semantic token names (e.g. `--color-page`, `--color-accent`, `--color-text`, `--spacing-md`) rather than arbitrary ad-hoc numbers or palette values.
- **Theme-Agnostic Stability**: Future authorized institutional branding can update underlying token values without altering component markup or layout contracts.

## Accessible Global Layout (WEB-006)

- **Reusable Layout Architecture**: Replaced foundation boilerplate with structured global layout primitives (`SiteHeader`, `SiteFooter`, `SiteContainer`) in `components/layout/`.
- **Primary Landmark Region**: Exactly one `<main id="main-content">` landmark rendered in `RootLayout`, ensuring full screen-reader compliance and predictable DOM landmarks.
- **Accessible Skip Navigation**: A high-contrast keyboard skip link (`href="#main-content"`) styled with WEB-005 focus ring tokens, revealed upon keyboard focus.
- **Responsive Container Primitive**: `SiteContainer` standardizes responsive horizontal padding (`px-4 sm:px-6 lg:px-8`) and provides `standard` (64rem), `narrow` (48rem), and `wide` (80rem) variants mapped to WEB-005 container tokens without duplicating `max-w-*` strings.
- **Clean Semantic Landmarks**: Reusable `<header>` and `<footer>` components use native HTML5 landmark elements without redundant ARIA role attributes (`role="banner"`, `role="contentinfo"`).
- **Navigation Decoupling**: Global navigation menus and responsive drawer controls are intentionally decoupled from layout chrome:
  - `WEB-007 = desktop navigation`
  - `WEB-008 = mobile navigation`

## Accessible Desktop Navigation (WEB-007)

- **Desktop Navigation Component**: Created `components/navigation/DesktopNavigation.tsx`, integrated directly within `SiteHeader` wrapped by `SiteContainer`.
- **Architectural Public Routes Only**: Exclusively targets verified, existing top-level route shells:
  - Primary Sections: `/about`, `/admissions`, `/academics`, `/research`, `/campus-life`, `/placements`, `/campuses`
  - Utility/Secondary Links: `/faculty`, `/notices`, `/events`, `/search`
- **Server Component Architecture**: Implemented 100% as a Server Component without `"use client"`, avoiding client-side hydration cost and eliminating unnecessary pathname-tracking rerenders.
- **Accessible Landmarks & Lists**: Declares `<nav aria-label="Primary navigation">` with structured `<ul>` and `<li>` items.
- **Semantic Focus & Tokens**: Consumes WEB-005 `--color-focus` with explicit, high-contrast `:focus-visible` styling, without hover-only dependencies.
- **Responsive Viewport Control**: Visible on desktop viewports (`hidden lg:flex`), cleanly hiding on mobile and tablet widths where mobile interaction is intentionally deferred to `WEB-008`.

## Accessible Mobile Navigation (WEB-008)

- **Mobile Navigation Component**: Created `components/navigation/MobileNavigation.tsx` as an isolated Client Component (`"use client"`), preserving `SiteHeader` and `RootLayout` as pure Server Components.
- **Accessible Trigger & ARIA State**: Features a native `<button type="button">` element with dynamic `aria-expanded` and `aria-controls="mobile-navigation-menu"`, hidden on desktop viewports (`lg:hidden`).
- **Focus Management & Containment**:
  - Automatically shifts focus into the drawer upon opening.
  - Intercepts Escape key to cleanly dismiss the drawer and returns focus to the trigger button.
  - Implements modal focus trap (cycling Tab and Shift+Tab) within active drawer.
- **Scroll Locking**: Temporarily sets `document.body.style.overflow = "hidden"` while the drawer is active, preventing background scroll bleed.
- **Shared Architecture Model**: Reuses `PRIMARY_NAV_ITEMS` and `UTILITY_NAV_ITEMS` from `lib/navigation.ts`, linking exclusively to verified existing route shells.
- **Design Tokens**: Fully styled using WEB-005 semantic color, surface, border, and focus ring tokens (`--color-focus`).

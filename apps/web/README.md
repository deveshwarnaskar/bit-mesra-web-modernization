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
- `/about` — Institute overview and governance shell
- `/admissions` — Admissions guidelines and schedules shell
- `/academics` — Academic departments and programmes shell
- `/research` — Research centres and publications shell
- `/campus-life` — Student life and facilities shell
- `/placements` — Career services and recruitment shell
- `/notices` — Official circulars and notifications shell
- `/events` — Institutional conferences and seminars shell
- `/campuses` — Main and extension campuses shell
- `/faculty` — Public faculty directory shell
- `/search` — Site search boundary shell

## Architectural Rules

1. **Server Components by Default**: All layout and page components render on the server. The `"use client"` directive is restricted to interactive controls requiring browser events.
2. **No Hard-Coded Institutional Facts**: Institutional claims, faculty lists, course syllabi, and administrative data are never hard-coded into JSX. Content is served through the `ContentRepository` contract.
3. **No Authentication or Fake Logins**: The prototype covers public web information architecture only. ERP, student, and staff transactional systems remain protected external services.
4. **No Component Framework Overkill**: Core styling is handled cleanly via native semantic HTML and Tailwind CSS without heavy external UI component suites.
5. **Accessibility from Foundation**: Every page incorporates semantic landmarks (`<header>`, `<main id="main-content">`, `<footer>`), skip-to-main-content navigation, and valid document structure targeting WCAG 2.2 AA.

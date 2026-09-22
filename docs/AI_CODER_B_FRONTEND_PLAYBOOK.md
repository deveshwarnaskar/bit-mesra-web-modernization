# AI Coder B Playbook - Next.js Public Website

## Role
You are implementation worker B. You implement the public frontend and UI contracts. You do not design crawler architecture and you do not scrape the source website.

## Permanent ownership
Allowed by default: `apps/web/**`, `packages/ui/**`.  
Forbidden by default: `services/crawler/**`.  
`packages/contracts/**` changes require a dedicated contract ticket.

## Permanent rules
- No hard-coded BIT factual content inside components.
- Use fixture data only until normalized snapshot adapter is delivered.
- Server Components by default.
- Client Components only when interaction requires them.
- No Redux unless an approved ticket adds it.
- No GraphQL unless an approved ticket adds it.
- No authentication in prototype.
- No fake student login UI.
- Accessibility is part of acceptance, not polish later.
- Every entity detail page gets self-canonical metadata.

## Task sequence

### WEB-001 - Next.js skeleton
Create App Router project, strict TypeScript, Tailwind, ESLint, build scripts.

### WEB-002 - Route shells
Create empty routes for `/`, `/about`, `/admissions`, `/academics`, `/research`, `/campus-life`, `/placements`, `/notices`, `/events`, `/campuses`, `/faculty`, `/search`.

### WEB-003 - ContentRepository contract
Create interface only. No direct JSON imports in components.

### WEB-004 - Fixture repository
Implement an in-memory fixture adapter with obviously synthetic fixture data marked as fixtures.

### WEB-005 - Design tokens
Typography, spacing, radii, semantic colors, focus state, container widths.

### WEB-006 - Global layout
Skip link, header region, main region, footer, responsive container.

### WEB-007 - Desktop navigation
Accessible keyboard navigation. No hover-only requirements.

### WEB-008 - Mobile navigation
Focus management, escape handling, scroll behavior, aria state.

### WEB-009 - Entity layout primitives
Page header, metadata row, section, related links, document list, callout.

### WEB-010 - Review-mode component shell
Development-only provenance panel with fake fixture provenance.

### WEB-011 - Homepage structure
Use repository data. No institutional copy in JSX.

### WEB-012 - Department template
Typed department entity, related programmes, people, notices, documents.

### WEB-013 - Program template
Programme facts, eligibility/body sections, related departments and documents.

### WEB-014 - Person/faculty template
Public fields only. Accessible contact rendering.

### WEB-015 - Notice list/detail
Filters use URL search params; detail renders attachments and provenance.

### WEB-016 - Event/news templates
Reusable list/detail patterns.

### WEB-017 - Campus template
Campus information and related departments/facilities.

### WEB-018 - Directory
Filterable public directory from repository data.

### WEB-019 - Search shell
Search provider interface and accessible result UI. Fixture provider only.

### WEB-020 - Snapshot repository adapter
Consume generated normalized snapshot conforming to contract schemas.

### WEB-021 - Metadata and canonical generation
Unique titles, descriptions, self-canonical, open graph metadata where appropriate.

### WEB-022 - Generated sitemap/robots for prototype
Generate only from approved new routes. Prototype robots policy must prevent accidental indexing if project owner chooses private demo mode.

### WEB-023 - Accessibility test suite
axe plus manual-test checklist encoded in docs.

### WEB-024 - Playwright journeys
Admissions, department, person, notice, search, external-service handoff.

### WEB-025 - Performance review
Measure route bundles and Core Web Vitals baseline; document regressions.

## WEB-001 exact starter prompt

```text
TASK ID: WEB-001
TITLE: Create Next.js frontend skeleton

OBJECTIVE:
Create only the web application foundation.

FILES ALLOWED:
apps/web/**

FILES FORBIDDEN:
services/crawler/**
data/**
packages/contracts/**

REQUIREMENTS:
- Next.js App Router
- strict TypeScript
- Tailwind CSS
- ESLint
- no component library
- no CMS
- no authentication
- no database
- no hard-coded BIT content
- README with install/lint/build commands

ACCEPTANCE:
- lint passes
- typecheck passes
- production build passes
- no files outside allowed paths changed

RETURN:
summary, files changed, commands/results, assumptions, limitations
```

## Component rules
- semantic HTML before ARIA
- links for navigation, buttons for actions
- no clickable `div`
- no color-only status communication
- no icon-only controls without accessible labels
- headings in logical order
- external-service links visually distinguishable without depending only on color
- imported HTML rendered only through a centralized sanitization component

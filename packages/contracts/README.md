# Shared Content Model Contracts (`packages/contracts`)

This package provides the canonical shared JSON Schema contracts for the BIT Mesra Public Web Modernization project.

## Purpose & Architecture

1. **Shared Source of Truth**: This package defines the binding content contracts consumed both by crawler normalized-output extractors (`services/crawler`) and frontend content adapters (`apps/web`).
2. **Common Baseline Established in Gate 1**: In accordance with `MASTER_SPEC` Gate 1 exit criteria, this package establishes common foundation schemas (`common.schema.json`) defining:
   - `verificationState`
   - `contentStatus`
   - `sourceProvenance`
   - `baseEntity`
3. **No Speculative Entity Schemas**: Specific institutional entity schemas (such as `Campus`, `Department`, `Program`, `Person`, `Notice`, `Event`, `Document`) are deliberately deferred until Gate 4, when real discovery evidence and extraction samples inform exact schema requirements.
4. **Independent Evolution Prohibited**: Neither the crawler nor the frontend may invent independent or incompatible content schemas. All shared data schemas must originate in this package.
5. **Additive Versioning**: Contract schemas use JSON Schema Draft 2020-12 and stable URN identifiers (`urn:bit-mesra-modernization:contracts:*`). Schema updates must be additive and explicitly versioned under `schemas/v<n>/` rather than silently rewritten in place.

## Package Structure

```text
packages/contracts/
├── package.json
├── manifest.json
├── README.md
├── schemas/
│   └── v1/
│       └── common.schema.json
└── scripts/
    └── validate.mjs
```

## Verification

Run the package validation suite using Node built-ins:

```bash
# From packages/contracts:
node scripts/validate.mjs
npm test
```

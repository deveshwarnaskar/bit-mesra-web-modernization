import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webRoot = path.resolve(__dirname, "..");
const entityDir = path.join(webRoot, "components/entity");

const pageHeaderPath = path.join(entityDir, "PageHeader.tsx");
const metadataRowPath = path.join(entityDir, "MetadataRow.tsx");
const contentSectionPath = path.join(entityDir, "ContentSection.tsx");
const relatedLinksPath = path.join(entityDir, "RelatedLinks.tsx");
const documentListPath = path.join(entityDir, "DocumentList.tsx");
const calloutPath = path.join(entityDir, "Callout.tsx");
const indexPath = path.join(entityDir, "index.ts");
const packageJsonPath = path.join(webRoot, "package.json");

const pageHeaderContent = fs.readFileSync(pageHeaderPath, "utf-8");
const metadataRowContent = fs.readFileSync(metadataRowPath, "utf-8");
const contentSectionContent = fs.readFileSync(contentSectionPath, "utf-8");
const relatedLinksContent = fs.readFileSync(relatedLinksPath, "utf-8");
const documentListContent = fs.readFileSync(documentListPath, "utf-8");
const calloutContent = fs.readFileSync(calloutPath, "utf-8");
const indexContent = fs.readFileSync(indexPath, "utf-8");
const packageJson = JSON.parse(fs.readFileSync(packageJsonPath, "utf-8"));

const allEntityFiles = [
  { name: "PageHeader.tsx", content: pageHeaderContent },
  { name: "MetadataRow.tsx", content: metadataRowContent },
  { name: "ContentSection.tsx", content: contentSectionContent },
  { name: "RelatedLinks.tsx", content: relatedLinksContent },
  { name: "DocumentList.tsx", content: documentListContent },
  { name: "Callout.tsx", content: calloutContent },
  { name: "index.ts", content: indexContent },
];

// =============================================================================
// 1. Files & Barrel Exports
// =============================================================================

test("entity-primitives - all required primitive files exist", () => {
  const files = [
    pageHeaderPath,
    metadataRowPath,
    contentSectionPath,
    relatedLinksPath,
    documentListPath,
    calloutPath,
    indexPath,
  ];
  for (const filePath of files) {
    assert.ok(fs.existsSync(filePath), `${path.basename(filePath)} must exist`);
  }
});

test("entity-primitives - index.ts re-exports all 6 primitives and their types", () => {
  const requiredExports = [
    "PageHeader",
    "PageHeaderProps",
    "MetadataRow",
    "MetadataRowProps",
    "MetadataItem",
    "ContentSection",
    "ContentSectionProps",
    "RelatedLinks",
    "RelatedLinksProps",
    "RelatedLinkItem",
    "DocumentList",
    "DocumentListProps",
    "formatByteSize",
    "formatMimeType",
    "Callout",
    "CalloutProps",
    "CalloutVariant",
  ];
  for (const exp of requiredExports) {
    assert.ok(
      indexContent.includes(exp),
      `components/entity/index.ts must export ${exp}`
    );
  }
});

// =============================================================================
// 2. Server Component Isolation (no "use client")
// =============================================================================

test("entity-primitives - all entity primitives are Server Components without 'use client'", () => {
  for (const file of allEntityFiles) {
    assert.ok(
      !file.content.includes('"use client"') && !file.content.includes("'use client'"),
      `${file.name} must remain a Server Component without 'use client'`
    );
  }
});

// =============================================================================
// 3. PageHeader
// =============================================================================

test("entity-primitives - PageHeader renders semantic <header> and primary <h1> title", () => {
  assert.ok(
    pageHeaderContent.includes("<header"),
    "PageHeader must render a semantic <header> element"
  );
  assert.ok(
    pageHeaderContent.includes("<h1"),
    "PageHeader must render a primary <h1> element for the title"
  );
  assert.ok(
    pageHeaderContent.includes("{title}"),
    "PageHeader must display the required title"
  );
});

test("entity-primitives - PageHeader supports optional eyebrow, summary, and status", () => {
  assert.ok(
    pageHeaderContent.includes("eyebrow"),
    "PageHeader must support optional eyebrow"
  );
  assert.ok(
    pageHeaderContent.includes("summary"),
    "PageHeader must support optional summary"
  );
  assert.ok(
    pageHeaderContent.includes("status"),
    "PageHeader must support optional status"
  );
});

test("entity-primitives - PageHeader communicates status with explicit text, not color only", () => {
  assert.ok(
    pageHeaderContent.includes("<span className=\"sr-only\">Status: </span>") ||
      pageHeaderContent.includes("Status:"),
    "PageHeader status badge must include accessible text prefix"
  );
  assert.ok(
    pageHeaderContent.includes("{status}"),
    "PageHeader status badge must render textual status value"
  );
});

test("entity-primitives - PageHeader supports children slot for metadata/actions", () => {
  assert.ok(
    pageHeaderContent.includes("{children}"),
    "PageHeader must render children slot when provided"
  );
});

// =============================================================================
// 4. MetadataRow
// =============================================================================

test("entity-primitives - MetadataRow uses semantic <dl>, <dt>, and <dd>", () => {
  assert.ok(
    metadataRowContent.includes("<dl"),
    "MetadataRow must render a semantic <dl> element"
  );
  assert.ok(
    metadataRowContent.includes("<dt"),
    "MetadataRow must render semantic <dt> elements for item labels"
  );
  assert.ok(
    metadataRowContent.includes("<dd"),
    "MetadataRow must render semantic <dd> elements for item values"
  );
  assert.ok(
    !metadataRowContent.includes("<table"),
    "MetadataRow must not use <table> for simple metadata"
  );
});

test("entity-primitives - MetadataRow accepts readonly typed items and handles empty data", () => {
  assert.ok(
    metadataRowContent.includes("readonly items: readonly MetadataItem[]"),
    "MetadataRow must accept readonly items array"
  );
  assert.ok(
    metadataRowContent.includes("return null"),
    "MetadataRow must return null when items are empty or invalid"
  );
});

// =============================================================================
// 5. ContentSection
// =============================================================================

test("entity-primitives - ContentSection uses semantic <section> and supports heading hierarchy", () => {
  assert.ok(
    contentSectionContent.includes("<section"),
    "ContentSection must render a semantic <section> element"
  );
  assert.ok(
    contentSectionContent.includes("headingLevel"),
    "ContentSection must support customizable headingLevel"
  );
  assert.ok(
    contentSectionContent.includes("HeadingTag"),
    "ContentSection must dynamically render heading level tag"
  );
});

test("entity-primitives - ContentSection supports optional id and description", () => {
  assert.ok(
    contentSectionContent.includes("id={id}"),
    "ContentSection must support optional id attribute for anchor linking"
  );
  assert.ok(
    contentSectionContent.includes("description"),
    "ContentSection must support optional description"
  );
  assert.ok(
    contentSectionContent.includes("{children}"),
    "ContentSection must render children"
  );
});

test("entity-primitives - ContentSection does not contain HTML parsing or dangerouslySetInnerHTML", () => {
  assert.ok(
    !contentSectionContent.includes("dangerouslySetInnerHTML"),
    "ContentSection must not use dangerouslySetInnerHTML"
  );
});

// =============================================================================
// 6. RelatedLinks
// =============================================================================

test("entity-primitives - RelatedLinks uses semantic <ul> and <li> elements", () => {
  assert.ok(
    relatedLinksContent.includes("<ul"),
    "RelatedLinks must render a semantic <ul> element"
  );
  assert.ok(
    relatedLinksContent.includes("<li"),
    "RelatedLinks must render semantic <li> elements for link items"
  );
  assert.ok(
    !relatedLinksContent.includes("<div onClick") && !relatedLinksContent.includes("<span onClick"),
    "RelatedLinks must not use clickable divs or spans"
  );
});

test("entity-primitives - RelatedLinks uses Next.js Link for internal links", () => {
  assert.ok(
    relatedLinksContent.includes('import Link from "next/link"'),
    "RelatedLinks must import Link from next/link"
  );
  assert.ok(
    relatedLinksContent.includes("<Link"),
    "RelatedLinks must use <Link> for internal links"
  );
});

test("entity-primitives - RelatedLinks handles external links safely with rel='noopener noreferrer'", () => {
  assert.ok(
    relatedLinksContent.includes('target="_blank"'),
    "External links must specify target='_blank'"
  );
  assert.ok(
    relatedLinksContent.includes('rel="noopener noreferrer"'),
    "External links must specify safe rel='noopener noreferrer'"
  );
});

test("entity-primitives - RelatedLinks communicates external state beyond color alone", () => {
  assert.ok(
    relatedLinksContent.includes("opens in new tab"),
    "External links must include accessible screen-reader text indicator"
  );
  assert.ok(
    relatedLinksContent.includes("↗"),
    "External links must include visible textual indicator glyph"
  );
});

test("entity-primitives - RelatedLinks handles empty link list gracefully", () => {
  assert.ok(
    relatedLinksContent.includes("return null"),
    "RelatedLinks must return null when links array is empty"
  );
});

test("entity-primitives - RelatedLinks provides visible keyboard focus styles", () => {
  assert.ok(
    relatedLinksContent.includes("focus-visible:outline-") &&
      relatedLinksContent.includes("--color-focus"),
    "RelatedLinks must use semantic --color-focus token for keyboard focus"
  );
});

// =============================================================================
// 7. DocumentList
// =============================================================================

test("entity-primitives - DocumentList reuses existing Document type from @/lib/content/types", () => {
  assert.ok(
    documentListContent.includes('import type { Document } from "@/lib/content/types"'),
    "DocumentList must import and reuse existing Document type from @/lib/content/types"
  );
  assert.ok(
    !documentListContent.includes("interface Document ") &&
      !documentListContent.includes("type Document ="),
    "DocumentList must not declare a duplicate competing Document model"
  );
});

test("entity-primitives - DocumentList uses semantic <ul> and <li> and links originalUrl", () => {
  assert.ok(
    documentListContent.includes("<ul"),
    "DocumentList must render a semantic <ul> element"
  );
  assert.ok(
    documentListContent.includes("<li"),
    "DocumentList must render semantic <li> elements"
  );
  assert.ok(
    documentListContent.includes("href={doc.originalUrl}"),
    "DocumentList must link each item to originalUrl"
  );
  assert.ok(
    documentListContent.includes('rel="noopener noreferrer"'),
    "DocumentList must use safe rel='noopener noreferrer'"
  );
});

test("entity-primitives - DocumentList supports optional MIME, byteSize, date, and archive status", () => {
  assert.ok(
    documentListContent.includes("formatMimeType"),
    "DocumentList must support MIME type formatting"
  );
  assert.ok(
    documentListContent.includes("formatByteSize"),
    "DocumentList must support byte size formatting"
  );
  assert.ok(
    documentListContent.includes("publishedDate"),
    "DocumentList must support publishedDate"
  );
  assert.ok(
    documentListContent.includes("archiveStatus"),
    "DocumentList must support archiveStatus"
  );
});

test("entity-primitives - DocumentList does not assume all documents are PDFs", () => {
  assert.ok(
    documentListContent.includes("DOC") || documentListContent.includes("msword"),
    "DocumentList formatMimeType must support non-PDF formats"
  );
  assert.ok(
    documentListContent.includes("mimeType.split"),
    "DocumentList formatMimeType must provide generic fallback for any MIME type"
  );
});

test("entity-primitives - DocumentList does not make network or repository calls", () => {
  assert.ok(
    !documentListContent.match(/\bfetch\s*\(/) &&
      !documentListContent.match(/\bgetRepository\s*\(/) &&
      !documentListContent.match(/import\s+.*from\s+["'].*repository["']/),
    "DocumentList must be purely presentational without network or repository access"
  );
});

test("entity-primitives - DocumentList handles empty list gracefully", () => {
  assert.ok(
    documentListContent.includes("return null"),
    "DocumentList must return null when documents array is empty"
  );
});

// =============================================================================
// 8. Callout
// =============================================================================

test("entity-primitives - Callout supports all required variants (info, warning, success, neutral)", () => {
  const variants = ["info", "warning", "success", "neutral"];
  for (const v of variants) {
    assert.ok(
      calloutContent.includes(`"${v}"`),
      `Callout must support variant '${v}'`
    );
  }
});

test("entity-primitives - Callout communicates meaning textually and structurally, not color only", () => {
  assert.ok(
    calloutContent.includes("Notice") &&
      calloutContent.includes("Warning") &&
      calloutContent.includes("Success") &&
      calloutContent.includes("Note"),
    "Callout must provide explicit textual labels for each variant"
  );
});

test("entity-primitives - Callout does not misuse role='alert' for static content", () => {
  assert.ok(
    !/<[^>]+role=["']alert["']/.test(calloutContent),
    "Callout must not use role='alert' attribute for static content"
  );
  assert.ok(
    calloutContent.includes("<aside"),
    "Callout should use semantic <aside> element"
  );
});

test("entity-primitives - Callout has zero icon package dependencies", () => {
  assert.ok(
    !calloutContent.includes("lucide") &&
      !calloutContent.includes("heroicons") &&
      !calloutContent.includes("react-icons") &&
      !calloutContent.includes("@tabler"),
    "Callout must not import external icon packages"
  );
});

// =============================================================================
// 9. Cross-Cutting Design System & Clean Architecture Rules
// =============================================================================

test("entity-primitives - uses semantic design tokens rather than hardcoded palette classes", () => {
  for (const file of allEntityFiles) {
    const rawBlueMatches = file.content.match(/\b(bg|text|border)-blue-\d{2,3}\b/g);
    const rawGrayMatches = file.content.match(/\b(bg|text|border)-(gray|zinc|slate)-\d{2,3}\b/g);

    assert.ok(
      !rawBlueMatches,
      `${file.name} must not use hard-coded Tailwind blue palette classes; found: ${rawBlueMatches}`
    );
    assert.ok(
      !rawGrayMatches,
      `${file.name} must not use hard-coded Tailwind gray/slate palette classes; found: ${rawGrayMatches}`
    );
    assert.ok(
      file.content.includes("var(--color-") || file.name === "index.ts",
      `${file.name} must reference semantic design tokens`
    );
  }
});

test("entity-primitives - package.json dependencies remain unchanged", () => {
  assert.deepEqual(
    Object.keys(packageJson.dependencies).sort(),
    ["next", "react", "react-dom", "sanitize-html"].sort(),
    "No new dependencies allowed in apps/web/package.json"
  );
});

test("entity-primitives - no unverified institutional facts introduced in primitive components", () => {
  const forbiddenFacts = [
    "Birla Institute of Technology",
    "Mesra, Ranchi",
    "Jharkhand 835215",
    "Deemed University",
    "NAAC A+",
    "NIRF",
    "1955",
    "B.M. Birla",
  ];
  for (const file of allEntityFiles) {
    for (const fact of forbiddenFacts) {
      assert.ok(
        !file.content.includes(fact),
        `${file.name} must not hardcode institutional facts like "${fact}"`
      );
    }
  }
});

test("entity-primitives - zero fixture imports or repository calls across all entity primitives", () => {
  for (const file of allEntityFiles) {
    assert.ok(
      !file.content.includes("@/lib/content/fixture") &&
        !file.content.includes("fixture-content-repository") &&
        !file.content.includes("SYNTHETIC_FIXTURE_STORE"),
      `${file.name} must not import fixture data directly`
    );
  }
});

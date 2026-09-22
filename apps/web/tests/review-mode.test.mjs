import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webRoot = path.resolve(__dirname, "..");
const reviewModeDir = path.join(webRoot, "features/review-mode");

const reviewPanelPath = path.join(reviewModeDir, "ReviewModePanel.tsx");
const indexPath = path.join(reviewModeDir, "index.ts");
const packageJsonPath = path.join(webRoot, "package.json");

const reviewPanelContent = fs.readFileSync(reviewPanelPath, "utf-8");
const indexContent = fs.readFileSync(indexPath, "utf-8");
const packageJson = JSON.parse(fs.readFileSync(packageJsonPath, "utf-8"));

// Synthetic sample fixture data conforming to https://fixture.invalid/
const syntheticProvenance = [
  {
    sourceUrl: "https://fixture.invalid/departments/cs",
    sourceSnapshotId: "snap-fixture-alpha-001",
    sourceSha256: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    extractedAt: "2026-09-22T10:00:00Z",
    extractorId: "bit-extractor-fixture",
    extractorVersion: "1.0.0",
    verification: "human-reviewed",
  },
  {
    sourceUrl: "https://fixture.invalid/notices/2026-01",
    sourceSnapshotId: "snap-fixture-beta-002",
    sourceSha256: "ca978112ca1bbdcafac231b39a23dc4da786eff8147c4e72b9807785afee48bb",
    extractedAt: "2026-09-22T11:00:00Z",
    extractorId: "bit-extractor-fixture",
    extractorVersion: "1.0.0",
    verification: "automatic",
  },
];

// =============================================================================
// 1 & 2. Existence & Feature Boundary
// =============================================================================

test("review-mode - ReviewModePanel exists under features/review-mode", () => {
  assert.ok(fs.existsSync(reviewPanelPath), "features/review-mode/ReviewModePanel.tsx must exist");
  assert.ok(
    reviewPanelContent.includes("export function ReviewModePanel") ||
      reviewPanelContent.includes("export default ReviewModePanel"),
    "ReviewModePanel must export component"
  );
});

test("review-mode - index.ts re-exports ReviewModePanel and its types", () => {
  assert.ok(fs.existsSync(indexPath), "features/review-mode/index.ts must exist");
  assert.ok(
    indexContent.includes("ReviewModePanel"),
    "features/review-mode/index.ts must export ReviewModePanel"
  );
  assert.ok(
    indexContent.includes("ReviewModePanelProps"),
    "features/review-mode/index.ts must export ReviewModePanelProps"
  );
});

// =============================================================================
// 3. Server Component Isolation
// =============================================================================

test("review-mode - ReviewModePanel is a Server Component without 'use client'", () => {
  assert.ok(
    !reviewPanelContent.includes('"use client"') && !reviewPanelContent.includes("'use client'"),
    "ReviewModePanel must be a Server Component without 'use client'"
  );
  assert.ok(
    !indexContent.includes('"use client"') && !indexContent.includes("'use client'"),
    "features/review-mode/index.ts must not include 'use client'"
  );
});

// =============================================================================
// 4 & 5. Type Contract Reuse
// =============================================================================

test("review-mode - imports and reuses SourceProvenance and ContentStatus from @/lib/content/types", () => {
  assert.ok(
    reviewPanelContent.includes('from "@/lib/content/types"') ||
      reviewPanelContent.includes("from '@/lib/content/types'"),
    "ReviewModePanel must import types from @/lib/content/types"
  );
  assert.ok(
    reviewPanelContent.includes("SourceProvenance"),
    "ReviewModePanel must reference SourceProvenance"
  );
  assert.ok(
    reviewPanelContent.includes("ContentStatus"),
    "ReviewModePanel must reference ContentStatus"
  );
});

test("review-mode - does not declare duplicate SourceProvenance or migration enums", () => {
  assert.ok(
    !reviewPanelContent.includes("interface SourceProvenance") &&
      !reviewPanelContent.includes("type SourceProvenance ="),
    "ReviewModePanel must not declare a duplicate SourceProvenance interface"
  );
  assert.ok(
    !reviewPanelContent.includes("enum MigrationAction") &&
      !reviewPanelContent.includes("type MigrationDisposition"),
    "ReviewModePanel must not invent unapproved migration disposition models"
  );
});

// =============================================================================
// 6, 7, 8. Entity Metadata Props
// =============================================================================

test("review-mode - supports entityId, entityType, and optional contentStatus", () => {
  assert.ok(
    reviewPanelContent.includes("entityId: string"),
    "ReviewModePanelProps must include entityId"
  );
  assert.ok(
    reviewPanelContent.includes("entityType: string"),
    "ReviewModePanelProps must include entityType"
  );
  assert.ok(
    reviewPanelContent.includes("contentStatus?: ContentStatus"),
    "ReviewModePanelProps must support optional contentStatus"
  );
  assert.ok(
    reviewPanelContent.includes("{entityId}"),
    "ReviewModePanel must display entityId"
  );
  assert.ok(
    reviewPanelContent.includes("{entityType}"),
    "ReviewModePanel must display entityType"
  );
  assert.ok(
    reviewPanelContent.includes("{contentStatus}"),
    "ReviewModePanel must display contentStatus when supplied"
  );
});

// =============================================================================
// 9 & 10. Readonly Provenance Array & Multiple Records
// =============================================================================

test("review-mode - supports readonly provenance array and multiple records", () => {
  assert.ok(
    reviewPanelContent.includes("readonly provenance: readonly SourceProvenance[]"),
    "ReviewModePanelProps must type provenance as readonly SourceProvenance[]"
  );
  assert.ok(
    reviewPanelContent.includes("provenance.map("),
    "ReviewModePanel must iterate over provenance records to support multiple entries"
  );
  assert.ok(
    reviewPanelContent.includes("<ul") && reviewPanelContent.includes("<li"),
    "ReviewModePanel must render provenance records in semantic <ul> and <li>"
  );
});

// =============================================================================
// 11-17. Field Presentations
// =============================================================================

test("review-mode - displays sourceUrl, snapshotId, full sourceSha256, extractedAt, extractor, and verification", () => {
  assert.ok(
    reviewPanelContent.includes("record.sourceUrl"),
    "ReviewModePanel must render record.sourceUrl"
  );
  assert.ok(
    reviewPanelContent.includes("record.sourceSnapshotId"),
    "ReviewModePanel must render record.sourceSnapshotId"
  );
  assert.ok(
    reviewPanelContent.includes("record.sourceSha256"),
    "ReviewModePanel must render record.sourceSha256"
  );
  assert.ok(
    reviewPanelContent.includes("record.extractedAt"),
    "ReviewModePanel must render record.extractedAt"
  );
  assert.ok(
    reviewPanelContent.includes("record.extractorId"),
    "ReviewModePanel must render record.extractorId"
  );
  assert.ok(
    reviewPanelContent.includes("record.extractorVersion"),
    "ReviewModePanel must render record.extractorVersion"
  );
  assert.ok(
    reviewPanelContent.includes("record.verification"),
    "ReviewModePanel must render record.verification textually"
  );
});

test("review-mode - sourceSha256 is displayed in full without truncation", () => {
  assert.ok(
    !reviewPanelContent.includes("sourceSha256.slice") &&
      !reviewPanelContent.includes("sourceSha256.substring") &&
      !reviewPanelContent.includes("sourceSha256.substr"),
    "ReviewModePanel must not truncate or slice sourceSha256"
  );
  assert.ok(
    reviewPanelContent.includes("break-all"),
    "ReviewModePanel must use break-all to safely display long SHA-256 values"
  );
});

// =============================================================================
// 18. Safe External Link
// =============================================================================

test("review-mode - source URL links safely with target='_blank' and rel='noopener noreferrer'", () => {
  assert.ok(
    reviewPanelContent.includes('target="_blank"'),
    "Source URL link must use target='_blank'"
  );
  assert.ok(
    reviewPanelContent.includes('rel="noopener noreferrer"'),
    "Source URL link must use safe rel='noopener noreferrer'"
  );
  assert.ok(
    reviewPanelContent.includes("opens external source in new tab") ||
      reviewPanelContent.includes("opens in new tab"),
    "Source URL link must include accessible screen-reader new-tab indicator"
  );
});

// =============================================================================
// 19 & 20. Semantics (<time>, <code>)
// =============================================================================

test("review-mode - uses semantic <time> for timestamp and <code> for hashes/identifiers", () => {
  assert.ok(
    /<time[^>]*dateTime=\{record\.extractedAt\}/.test(reviewPanelContent),
    "ReviewModePanel must render extraction timestamp inside semantic <time dateTime=...>"
  );
  assert.ok(
    reviewPanelContent.includes("<code") && reviewPanelContent.includes("</code>"),
    "ReviewModePanel must render hashes and snapshot IDs inside <code>"
  );
});

// =============================================================================
// 21 & 22. Warnings
// =============================================================================

test("review-mode - supports optional warnings rendered textually without color-only meaning", () => {
  assert.ok(
    reviewPanelContent.includes("warnings?: readonly string[]"),
    "ReviewModePanelProps must support optional warnings array"
  );
  assert.ok(
    reviewPanelContent.includes("Review Warnings"),
    "ReviewModePanel must include explicit textual label for warnings"
  );
  assert.ok(
    reviewPanelContent.includes("warnings.map("),
    "ReviewModePanel must iterate over warnings"
  );
});

// =============================================================================
// 23. Empty Provenance Handling
// =============================================================================

test("review-mode - explicitly renders 'No provenance records available.' when provenance is empty", () => {
  assert.ok(
    reviewPanelContent.includes("No provenance records available."),
    "ReviewModePanel must explicitly render 'No provenance records available.' for empty provenance"
  );
});

// =============================================================================
// 24 & 25. Production Guard
// =============================================================================

test("review-mode - production guard strictly returns null in production mode", () => {
  assert.ok(
    reviewPanelContent.includes('process.env.NODE_ENV === "production"'),
    "ReviewModePanel must check process.env.NODE_ENV === 'production'"
  );
  assert.ok(
    /if\s*\(\s*process\.env\.NODE_ENV\s*===\s*["']production["']\s*\)\s*\{\s*return\s+null;\s*\}/.test(
      reviewPanelContent
    ),
    "ReviewModePanel must return null when NODE_ENV is production"
  );
});

// =============================================================================
// 26-30. Clean Architecture & Purity Constraints
// =============================================================================

test("review-mode - no client-side environment checks or client state hooks", () => {
  assert.ok(
    !reviewPanelContent.includes("typeof window") &&
      !reviewPanelContent.includes("window.") &&
      !reviewPanelContent.includes("useState") &&
      !reviewPanelContent.includes("useEffect"),
    "ReviewModePanel must not use client-side browser checks or React state hooks"
  );
});

test("review-mode - no network fetch or repository queries", () => {
  assert.ok(
    !reviewPanelContent.match(/\bfetch\s*\(/) &&
      !reviewPanelContent.match(/\bgetRepository\s*\(/) &&
      !reviewPanelContent.match(/import\s+.*from\s+["'].*repository["']/),
    "ReviewModePanel must not make network requests or import ContentRepository"
  );
});

test("review-mode - no direct fixture data imports", () => {
  assert.ok(
    !reviewPanelContent.includes("@/lib/content/fixture") &&
      !reviewPanelContent.includes("fixture-content-repository") &&
      !reviewPanelContent.includes("SYNTHETIC_FIXTURE_STORE"),
    "ReviewModePanel must receive data strictly via props and not import fixtures directly"
  );
});

test("review-mode - no hardcoded real BIT institutional facts or unapproved URLs", () => {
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
  for (const fact of forbiddenFacts) {
    assert.ok(
      !reviewPanelContent.includes(fact),
      `ReviewModePanel must not hardcode institutional fact "${fact}"`
    );
  }
});

// =============================================================================
// 31 & 32. Dependencies & Design Tokens
// =============================================================================

test("review-mode - package.json dependencies remain unchanged", () => {
  assert.deepEqual(
    Object.keys(packageJson.dependencies).sort(),
    ["next", "react", "react-dom"].sort(),
    "No new dependencies allowed in apps/web/package.json"
  );
});

test("review-mode - uses semantic design tokens exclusively", () => {
  const rawBlueMatches = reviewPanelContent.match(/\b(bg|text|border)-blue-\d{2,3}\b/g);
  const rawGrayMatches = reviewPanelContent.match(/\b(bg|text|border)-(gray|zinc|slate)-\d{2,3}\b/g);

  assert.ok(
    !rawBlueMatches,
    `ReviewModePanel must not use hard-coded Tailwind blue palette classes; found: ${rawBlueMatches}`
  );
  assert.ok(
    !rawGrayMatches,
    `ReviewModePanel must not use hard-coded Tailwind gray/slate palette classes; found: ${rawGrayMatches}`
  );
  assert.ok(
    reviewPanelContent.includes("var(--color-"),
    "ReviewModePanel must reference semantic design tokens"
  );
});

// =============================================================================
// 33. Accessibility: No Fake Live Alerts
// =============================================================================

test("review-mode - does not misuse role='alert' for static content", () => {
  assert.ok(
    !/<[^>]+role=["']alert["']/.test(reviewPanelContent),
    "ReviewModePanel must not misuse role='alert' for static historical review content"
  );
  assert.ok(
    reviewPanelContent.includes("<details") && reviewPanelContent.includes("<summary"),
    "ReviewModePanel should use native HTML <details> and <summary> for disclosure"
  );
});

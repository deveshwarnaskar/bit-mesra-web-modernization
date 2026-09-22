import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webRoot = path.resolve(__dirname, "..");

const layoutPath = path.join(webRoot, "app/layout.tsx");
const siteHeaderPath = path.join(webRoot, "components/layout/SiteHeader.tsx");
const siteFooterPath = path.join(webRoot, "components/layout/SiteFooter.tsx");
const siteContainerPath = path.join(webRoot, "components/layout/SiteContainer.tsx");

const layoutContent = fs.readFileSync(layoutPath, "utf-8");

// 1. RootLayout contains one main landmark
test("global-layout - RootLayout contains exactly one main landmark", () => {
  const matches = layoutContent.match(/<main\b/g);
  assert.ok(matches, "RootLayout must contain a <main> element");
  assert.equal(matches.length, 1, "RootLayout must contain exactly one <main> landmark");
});

// 2. Main id is main-content
test("global-layout - main landmark has id 'main-content'", () => {
  assert.ok(
    /<main[^>]*id=["']main-content["']/.test(layoutContent),
    "main element must have id='main-content'"
  );
});

// 3. Skip link targets main-content
test("global-layout - skip link targets #main-content and has accessible focus styles", () => {
  assert.ok(
    /<a[^>]*href=["']#main-content["']/.test(layoutContent),
    "RootLayout must include a skip link targeting #main-content"
  );
  assert.ok(
    layoutContent.includes("Skip to main content"),
    "Skip link text must be 'Skip to main content'"
  );
  assert.ok(
    layoutContent.includes("sr-only") && layoutContent.includes("focus:not-sr-only"),
    "Skip link must use visually hidden styles with visible focus reveal"
  );
  assert.ok(
    layoutContent.includes("focus:outline-[var(--color-focus)]") ||
      layoutContent.includes("focus:outline-focus") ||
      layoutContent.includes("focus:ring-[var(--color-focus)]"),
    "Skip link must use semantic focus tokens"
  );
});

// 4. SiteHeader exists and exports component
test("global-layout - SiteHeader exists and exports component", () => {
  assert.ok(fs.existsSync(siteHeaderPath), "components/layout/SiteHeader.tsx must exist");
  const headerContent = fs.readFileSync(siteHeaderPath, "utf-8");
  assert.ok(
    headerContent.includes("export function SiteHeader") || headerContent.includes("export default SiteHeader"),
    "SiteHeader must export component"
  );
});

// 5. SiteFooter exists and exports component
test("global-layout - SiteFooter exists and exports component", () => {
  assert.ok(fs.existsSync(siteFooterPath), "components/layout/SiteFooter.tsx must exist");
  const footerContent = fs.readFileSync(siteFooterPath, "utf-8");
  assert.ok(
    footerContent.includes("export function SiteFooter") || footerContent.includes("export default SiteFooter"),
    "SiteFooter must export component"
  );
});

// 6. SiteContainer exists and exports component
test("global-layout - SiteContainer exists and exports component", () => {
  assert.ok(fs.existsSync(siteContainerPath), "components/layout/SiteContainer.tsx must exist");
  const containerContent = fs.readFileSync(siteContainerPath, "utf-8");
  assert.ok(
    containerContent.includes("export function SiteContainer") || containerContent.includes("export default SiteContainer"),
    "SiteContainer must export component"
  );
});

// 7. Semantic header element
test("global-layout - SiteHeader renders semantic <header> element without redundant role", () => {
  const headerContent = fs.readFileSync(siteHeaderPath, "utf-8");
  assert.ok(/<header\b/.test(headerContent), "SiteHeader must render a semantic <header> tag");
  assert.ok(!headerContent.includes('role="banner"'), "Do not add redundant role='banner' to native <header>");
});

// 8. Semantic footer element
test("global-layout - SiteFooter renders semantic <footer> element without redundant role", () => {
  const footerContent = fs.readFileSync(siteFooterPath, "utf-8");
  assert.ok(/<footer\b/.test(footerContent), "SiteFooter must render a semantic <footer> tag");
  assert.ok(!footerContent.includes('role="contentinfo"'), "Do not add redundant role='contentinfo' to native <footer>");
});

// 9. No 'use client' in global structural components
test("global-layout - structural components are Server Components without 'use client'", () => {
  const files = [layoutPath, siteHeaderPath, siteFooterPath, siteContainerPath];
  for (const file of files) {
    const content = fs.readFileSync(file, "utf-8");
    assert.ok(
      !content.includes('"use client"') && !content.includes("'use client'"),
      `${path.basename(file)} must not include 'use client'`
    );
  }
});

// 10. No navigation menu implementation yet (deferred to WEB-007)
test("global-layout - SiteHeader does not implement desktop navigation menu yet (WEB-007)", () => {
  const headerContent = fs.readFileSync(siteHeaderPath, "utf-8");
  assert.ok(!headerContent.includes("<nav"), "SiteHeader must not render <nav> menus before WEB-007");
});

// 11. No hamburger or menu toggle state yet (deferred to WEB-008)
test("global-layout - components do not implement hamburger menu or toggle state (WEB-008)", () => {
  const files = [layoutPath, siteHeaderPath, siteFooterPath, siteContainerPath];
  for (const file of files) {
    const content = fs.readFileSync(file, "utf-8");
    assert.ok(!content.includes("aria-expanded"), "No menu toggle state allowed in WEB-006");
    assert.ok(!content.includes("hamburger"), "No hamburger button in WEB-006");
    assert.ok(!content.includes("useState"), "No interactive state allowed in WEB-006 structural components");
  }
});

// 12. No external font dependency
test("global-layout - no external web font dependency imported", () => {
  const files = [layoutPath, siteHeaderPath, siteFooterPath, siteContainerPath];
  for (const file of files) {
    const content = fs.readFileSync(file, "utf-8");
    assert.ok(!content.includes("next/font"), "Must not import next/font");
    assert.ok(!content.includes("fonts.googleapis.com"), "Must not link to Google Fonts");
  }
});

// 13. No real institutional factual copy introduced
test("global-layout - no unverified institutional facts in layout components", () => {
  const combined = [
    layoutContent,
    fs.readFileSync(siteHeaderPath, "utf-8"),
    fs.readFileSync(siteFooterPath, "utf-8"),
  ].join(" ").toLowerCase();

  const forbiddenTerms = [
    "nirf",
    "vice chancellor",
    "registrar",
    "+91",
    "pin 835215",
    "ranchi, jharkhand",
    "department of",
  ];

  for (const term of forbiddenTerms) {
    assert.ok(
      !combined.includes(term),
      `Layout components must not introduce specific institutional claim: "${term}"`
    );
  }
});

// 14. Layout uses semantic token-oriented classes/styles
test("global-layout - uses semantic design tokens rather than hard-coded gray/blue palette classes", () => {
  assert.ok(
    layoutContent.includes("bg-[var(--color-page)]") || layoutContent.includes("bg-page"),
    "RootLayout body must use semantic page color"
  );
  assert.ok(
    layoutContent.includes("text-[var(--color-text)]") || layoutContent.includes("text-body"),
    "RootLayout body must use semantic text color"
  );

  const headerContent = fs.readFileSync(siteHeaderPath, "utf-8");
  assert.ok(
    headerContent.includes("var(--color-surface)") || headerContent.includes("bg-surface"),
    "SiteHeader must use semantic surface color"
  );

  const footerContent = fs.readFileSync(siteFooterPath, "utf-8");
  assert.ok(
    footerContent.includes("var(--color-surface)") || footerContent.includes("bg-surface"),
    "SiteFooter must use semantic surface color"
  );
});

// 15. Container variants exist
test("global-layout - SiteContainer supports standard, narrow, and wide variants", () => {
  const containerContent = fs.readFileSync(siteContainerPath, "utf-8");
  assert.ok(containerContent.includes("standard"), "SiteContainer must support standard variant");
  assert.ok(containerContent.includes("narrow"), "SiteContainer must support narrow variant");
  assert.ok(containerContent.includes("wide"), "SiteContainer must support wide variant");
  assert.ok(
    containerContent.includes("var(--container-narrow)") &&
      containerContent.includes("var(--container-standard)") &&
      containerContent.includes("var(--container-wide)"),
    "SiteContainer must use WEB-005 container tokens"
  );
});

// 16. No hard-coded duplicate max-width values spread across header/main/footer
test("global-layout - header, main, and footer avoid duplicated hard-coded max-width classes", () => {
  const headerContent = fs.readFileSync(siteHeaderPath, "utf-8");
  const footerContent = fs.readFileSync(siteFooterPath, "utf-8");

  assert.ok(!headerContent.includes("max-w-5xl") && !headerContent.includes("max-w-7xl"), "SiteHeader should delegate max-width to SiteContainer");
  assert.ok(!footerContent.includes("max-w-5xl") && !footerContent.includes("max-w-7xl"), "SiteFooter should delegate max-width to SiteContainer");
  assert.ok(!layoutContent.includes("max-w-5xl") && !layoutContent.includes("max-w-7xl"), "RootLayout should delegate max-width to SiteContainer");
});

// 17. RootLayout renders SiteContainer within main
test("global-layout - RootLayout renders SiteContainer directly inside main#main-content", () => {
  assert.ok(
    layoutContent.includes("<SiteContainer>") || layoutContent.includes("<SiteContainer"),
    "RootLayout main must contain SiteContainer"
  );
});

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webRoot = path.resolve(__dirname, "..");

const navComponentPath = path.join(webRoot, "components/navigation/DesktopNavigation.tsx");
const navDataPath = path.join(webRoot, "lib/navigation.ts");
const siteHeaderPath = path.join(webRoot, "components/layout/SiteHeader.tsx");
const packageJsonPath = path.join(webRoot, "package.json");

const navContent = fs.readFileSync(navComponentPath, "utf-8");
const headerContent = fs.readFileSync(siteHeaderPath, "utf-8");
const navDataContent = fs.readFileSync(navDataPath, "utf-8");

// 1. DesktopNavigation exists
test("desktop-navigation - DesktopNavigation exists and exports component", () => {
  assert.ok(fs.existsSync(navComponentPath), "components/navigation/DesktopNavigation.tsx must exist");
  assert.ok(
    navContent.includes("export function DesktopNavigation") || navContent.includes("export default DesktopNavigation"),
    "DesktopNavigation must export component"
  );
});

// 2. SiteHeader renders DesktopNavigation
test("desktop-navigation - SiteHeader renders DesktopNavigation", () => {
  assert.ok(
    headerContent.includes("DesktopNavigation"),
    "SiteHeader must import and render DesktopNavigation"
  );
  assert.ok(
    headerContent.includes("<DesktopNavigation"),
    "SiteHeader must render <DesktopNavigation /> element"
  );
});

// 3. semantic <nav> exists
test("desktop-navigation - DesktopNavigation renders semantic <nav> element", () => {
  assert.ok(
    /<nav\b/.test(navContent),
    "DesktopNavigation must render semantic <nav> landmark"
  );
});

// 4. nav has accessible label
test("desktop-navigation - nav has accessible label (aria-label)", () => {
  assert.ok(
    /aria-label=["'][^"']+["']/.test(navContent),
    "<nav> must have an explicit aria-label attribute"
  );
  assert.ok(
    navContent.includes('aria-label="Primary navigation"') ||
      navContent.includes("aria-label='Primary navigation'"),
    "nav aria-label should clearly denote primary navigation"
  );
});

// 5. all navigation destinations correspond to existing route shells
test("desktop-navigation - all navigation destinations correspond to existing route shells", () => {
  const allowedRoutes = [
    "/",
    "/about",
    "/admissions",
    "/academics",
    "/research",
    "/campus-life",
    "/placements",
    "/notices",
    "/events",
    "/campuses",
    "/faculty",
    "/search",
  ];

  const hrefRegex = /href=["']([^"']+)["']/g;
  let match;
  const hrefsFound = [];
  while ((match = hrefRegex.exec(navContent)) !== null) {
    hrefsFound.push(match[1]);
  }

  const dataHrefRegex = /href:\s*["']([^"']+)["']/g;
  while ((match = dataHrefRegex.exec(navDataContent)) !== null) {
    hrefsFound.push(match[1]);
  }

  assert.ok(hrefsFound.length > 0, "Navigation must specify link href destinations");

  for (const href of hrefsFound) {
    assert.ok(
      allowedRoutes.includes(href),
      `Navigation destination "${href}" is not an approved existing route shell`
    );
  }

  const primaryKeys = ["/about", "/admissions", "/academics", "/research", "/campus-life", "/placements", "/campuses"];
  for (const key of primaryKeys) {
    assert.ok(hrefsFound.includes(key), `Primary navigation must include route: ${key}`);
  }
});

// 6. links use Next.js Link
test("desktop-navigation - links use Next.js Link component", () => {
  assert.ok(
    navContent.includes('from "next/link"') || navContent.includes("from 'next/link'"),
    "DesktopNavigation must import Link from 'next/link'"
  );
  assert.ok(
    /<Link\b/.test(navContent),
    "DesktopNavigation must render <Link> elements"
  );
});

// 7. no clickable div navigation
test("desktop-navigation - no clickable div or span navigation", () => {
  assert.ok(
    !navContent.includes("onClick"),
    "DesktopNavigation must not use onClick handlers for navigation"
  );
  assert.ok(
    !/<div[^>]*onClick/.test(navContent) && !/<span[^>]*onClick/.test(navContent),
    "No clickable divs or spans allowed for navigation"
  );
});

// 8. no button used for normal route navigation
test("desktop-navigation - no button element used for route navigation", () => {
  assert.ok(
    !/<button\b/.test(navContent),
    "DesktopNavigation must use semantic anchor/Link elements, not buttons, for route navigation"
  );
});

// 9. no "use client"
test("desktop-navigation - DesktopNavigation is a Server Component without 'use client'", () => {
  assert.ok(
    !navContent.includes('"use client"') && !navContent.includes("'use client'"),
    "DesktopNavigation must be a Server Component without 'use client'"
  );
});

// 10. no useState
test("desktop-navigation - no useState hook in navigation components", () => {
  assert.ok(!navContent.includes("useState"), "DesktopNavigation must not use useState");
  assert.ok(!headerContent.includes("useState"), "SiteHeader must not use useState");
});

// 11. no aria-expanded
test("desktop-navigation - no aria-expanded attribute in navigation components", () => {
  assert.ok(!navContent.includes("aria-expanded"), "DesktopNavigation must not use aria-expanded");
  assert.ok(!headerContent.includes("aria-expanded"), "SiteHeader must not use aria-expanded");
});

// 12. no hamburger implementation
test("desktop-navigation - no hamburger button implementation in WEB-007", () => {
  assert.ok(!navContent.toLowerCase().includes("hamburger"), "No hamburger in DesktopNavigation");
  assert.ok(!headerContent.toLowerCase().includes("hamburger"), "No hamburger in SiteHeader");
});

// 13. no dropdown/mega-menu state machinery
test("desktop-navigation - no dropdown or mega-menu state machinery", () => {
  const forbiddenPatterns = ["dropdown", "megamenu", "mega-menu", "popover", "accordion"];
  for (const pattern of forbiddenPatterns) {
    assert.ok(
      !navContent.toLowerCase().includes(pattern),
      `DesktopNavigation must not include complex ${pattern} state`
    );
  }
});

// 14. desktop visibility breakpoint exists
test("desktop-navigation - desktop visibility breakpoint exists (lg:flex or lg:block)", () => {
  assert.ok(
    navContent.includes("lg:flex") || navContent.includes("lg:block") || navContent.includes("lg:inline-flex"),
    "DesktopNavigation must specify desktop breakpoint visibility (e.g. lg:flex)"
  );
});

// 15. smaller-screen hiding behavior exists
test("desktop-navigation - smaller-screen hiding behavior exists (hidden class)", () => {
  assert.ok(
    navContent.includes("hidden lg:") || navContent.includes("hidden md:"),
    "DesktopNavigation must hide on small viewports with 'hidden' before breakpoint"
  );
});

// 16. keyboard focus styles exist
test("desktop-navigation - keyboard focus styles exist on navigation links", () => {
  assert.ok(
    navContent.includes("focus-visible:outline") || navContent.includes("focus:outline"),
    "Navigation links must provide explicit focus ring styling"
  );
});

// 17. focus uses semantic focus token
test("desktop-navigation - focus styling uses semantic focus token (--color-focus)", () => {
  assert.ok(
    navContent.includes("var(--color-focus)") || navContent.includes("outline-focus"),
    "Focus ring must use WEB-005 semantic --color-focus token"
  );
});

// 18. no external font/image dependency
test("desktop-navigation - no external font or image dependencies imported", () => {
  assert.ok(!navContent.includes("next/font"), "Must not import next/font");
  assert.ok(!navContent.includes("next/image"), "Must not import next/image");
  assert.ok(!navContent.includes("fonts.googleapis.com"), "Must not link to external fonts");
});

// 19. no new dependency
test("desktop-navigation - package.json dependencies remain unchanged", () => {
  const pkg = JSON.parse(fs.readFileSync(packageJsonPath, "utf-8"));
  const expectedDeps = ["next", "react", "react-dom", "sanitize-html"];
  assert.deepEqual(
    Object.keys(pkg.dependencies || {}).sort(),
    expectedDeps.sort(),
    "No new dependencies may be added"
  );
});

// 20. no real institutional factual content introduced
test("desktop-navigation - no real institutional facts introduced in navigation labels", () => {
  const text = (navContent + " " + navDataContent).toLowerCase();
  const forbiddenFacts = [
    "nirf",
    "vice chancellor",
    "dr. ",
    "prof. ",
    "engineering",
    "pharmacy",
    "management",
    "computer science",
    "fees",
    "hostel 1",
  ];
  for (const fact of forbiddenFacts) {
    assert.ok(
      !text.includes(fact),
      `Navigation must use architectural labels only; found: "${fact}"`
    );
  }
});

// 21. SiteContainer is still reused
test("desktop-navigation - SiteContainer is still reused in SiteHeader without duplicate max-width", () => {
  assert.ok(
    headerContent.includes("<SiteContainer>") || headerContent.includes("<SiteContainer"),
    "SiteHeader must continue to wrap layout in SiteContainer"
  );
  assert.ok(
    !headerContent.includes("max-w-5xl") && !headerContent.includes("max-w-7xl"),
    "SiteHeader must not introduce hard-coded max-width classes"
  );
});

// 22. semantic list markup for screen reader navigation
test("desktop-navigation - navigation links are structured in semantic list elements", () => {
  assert.ok(
    /<ul\b/.test(navContent) && /<li\b/.test(navContent),
    "Navigation links should be structured inside semantic <ul> and <li> elements"
  );
});

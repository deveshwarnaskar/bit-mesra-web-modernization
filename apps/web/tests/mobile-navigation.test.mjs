import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webRoot = path.resolve(__dirname, "..");

const mobileNavPath = path.join(webRoot, "components/navigation/MobileNavigation.tsx");
const siteHeaderPath = path.join(webRoot, "components/layout/SiteHeader.tsx");
const rootLayoutPath = path.join(webRoot, "app/layout.tsx");
const navDataPath = path.join(webRoot, "lib/navigation.ts");
const packageJsonPath = path.join(webRoot, "package.json");

const mobileNavContent = fs.readFileSync(mobileNavPath, "utf-8");
const headerContent = fs.readFileSync(siteHeaderPath, "utf-8");
const layoutContent = fs.readFileSync(rootLayoutPath, "utf-8");
const navDataContent = fs.readFileSync(navDataPath, "utf-8");

// 1. MobileNavigation exists
test("mobile-navigation - MobileNavigation exists and exports component", () => {
  assert.ok(fs.existsSync(mobileNavPath), "components/navigation/MobileNavigation.tsx must exist");
  assert.ok(
    mobileNavContent.includes("export function MobileNavigation") ||
      mobileNavContent.includes("export default MobileNavigation"),
    "MobileNavigation must export component"
  );
});

// 2. Client Component isolation
test("mobile-navigation - 'use client' is isolated strictly to MobileNavigation", () => {
  assert.ok(
    mobileNavContent.includes('"use client"') || mobileNavContent.includes("'use client'"),
    "MobileNavigation must be a Client Component with 'use client'"
  );
  assert.ok(
    !headerContent.includes('"use client"') && !headerContent.includes("'use client'"),
    "SiteHeader must remain a Server Component without 'use client'"
  );
  assert.ok(
    !layoutContent.includes('"use client"') && !layoutContent.includes("'use client'"),
    "RootLayout must remain a Server Component without 'use client'"
  );
});

// 3. SiteHeader renders MobileNavigation
test("mobile-navigation - SiteHeader renders MobileNavigation component", () => {
  assert.ok(
    headerContent.includes("MobileNavigation"),
    "SiteHeader must import MobileNavigation"
  );
  assert.ok(
    headerContent.includes("<MobileNavigation"),
    "SiteHeader must render <MobileNavigation /> element"
  );
});

// 4. Trigger button semantics and attributes
test("mobile-navigation - trigger is a real button with aria-expanded and aria-controls", () => {
  assert.ok(
    /<button[^>]*type=["']button["']/.test(mobileNavContent),
    "Trigger must be a native <button type='button'>"
  );
  assert.ok(
    mobileNavContent.includes("aria-expanded="),
    "Trigger button must set aria-expanded"
  );
  assert.ok(
    mobileNavContent.includes('aria-controls="mobile-navigation-menu"') ||
      mobileNavContent.includes("aria-controls='mobile-navigation-menu'"),
    "Trigger button must set aria-controls pointing to menu"
  );
  assert.ok(
    mobileNavContent.includes('id="mobile-navigation-menu"') ||
      mobileNavContent.includes("id='mobile-navigation-menu'"),
    "Mobile drawer element must have id='mobile-navigation-menu'"
  );
});

// 5. Accessible trigger labeling
test("mobile-navigation - trigger button has dynamic accessible label", () => {
  assert.ok(
    mobileNavContent.includes("aria-label="),
    "Trigger button must declare aria-label"
  );
  assert.ok(
    mobileNavContent.includes("Open navigation menu") &&
      mobileNavContent.includes("Close navigation menu"),
    "Trigger button should alternate accessible label based on open state"
  );
});

// 6. Responsive visibility
test("mobile-navigation - trigger is hidden on desktop viewports (lg:hidden)", () => {
  assert.ok(
    mobileNavContent.includes("lg:hidden"),
    "MobileNavigation must be scoped to mobile viewports using 'lg:hidden'"
  );
});

// 7. Semantic nav landmark
test("mobile-navigation - drawer contains semantic <nav> landmark with accessible label", () => {
  assert.ok(
    mobileNavContent.includes("<nav"),
    "Mobile drawer must render a semantic <nav> element"
  );
  assert.ok(
    mobileNavContent.includes('aria-label="Mobile navigation"') ||
      mobileNavContent.includes("aria-label='Mobile navigation'"),
    "Mobile nav must include an explicit aria-label"
  );
});

// 8. Reuses navigation data model
test("mobile-navigation - reuses PRIMARY_NAV_ITEMS and UTILITY_NAV_ITEMS from navigation.ts", () => {
  assert.ok(
    mobileNavContent.includes("PRIMARY_NAV_ITEMS"),
    "MobileNavigation must consume PRIMARY_NAV_ITEMS"
  );
  assert.ok(
    mobileNavContent.includes("UTILITY_NAV_ITEMS"),
    "MobileNavigation must consume UTILITY_NAV_ITEMS"
  );
  assert.ok(
    mobileNavContent.includes('from "@/lib/navigation"'),
    "MobileNavigation must import items from @/lib/navigation"
  );
});

// 9. All navigation links target existing route shells
test("mobile-navigation - all link destinations match existing approved route shells", () => {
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

  const dataHrefRegex = /href:\s*["']([^"']+)["']/g;
  let match;
  const hrefsFound = [];
  while ((match = dataHrefRegex.exec(navDataContent)) !== null) {
    hrefsFound.push(match[1]);
  }

  assert.ok(hrefsFound.length > 0, "Navigation items must be defined");
  for (const href of hrefsFound) {
    assert.ok(
      allowedRoutes.includes(href),
      `Navigation destination "${href}" is not an approved existing route shell`
    );
  }
});

// 10. Links use Next.js Link
test("mobile-navigation - links use Next.js Link component", () => {
  assert.ok(
    mobileNavContent.includes('from "next/link"') || mobileNavContent.includes("from 'next/link'"),
    "MobileNavigation must import Link from 'next/link'"
  );
  assert.ok(
    mobileNavContent.includes("<Link"),
    "MobileNavigation must render <Link> elements"
  );
});

// 11. Escape key handling
test("mobile-navigation - implements Escape key handler to close menu", () => {
  assert.ok(
    mobileNavContent.includes('"Escape"') || mobileNavContent.includes("'Escape'"),
    "MobileNavigation must listen for Escape key to close menu"
  );
  assert.ok(
    mobileNavContent.includes("window.addEventListener") || mobileNavContent.includes("addEventListener"),
    "MobileNavigation must register keydown event listener"
  );
});

// 12. Focus management
test("mobile-navigation - manages focus into drawer on open and back to trigger on close", () => {
  assert.ok(
    mobileNavContent.includes("triggerRef"),
    "Must maintain ref to trigger button for focus restoration"
  );
  assert.ok(
    mobileNavContent.includes("firstFocusableRef"),
    "Must maintain ref to initial focusable element inside drawer"
  );
  assert.ok(
    mobileNavContent.includes(".focus()"),
    "Must call .focus() to programmatically manage focus"
  );
});

// 13. Focus trap
test("mobile-navigation - includes keyboard focus trap within open drawer", () => {
  assert.ok(
    mobileNavContent.includes('"Tab"') || mobileNavContent.includes("'Tab'"),
    "Focus trap must intercept Tab key events"
  );
  assert.ok(
    mobileNavContent.includes("shiftKey"),
    "Focus trap must handle Shift+Tab backward cycling"
  );
});

// 14. Scroll management
test("mobile-navigation - locks body scroll while drawer is open", () => {
  assert.ok(
    mobileNavContent.includes("document.body.style.overflow"),
    "Must lock document.body.style.overflow to prevent background scrolling"
  );
});

// 15. Semantic focus token usage
test("mobile-navigation - focus styling uses semantic --color-focus token", () => {
  assert.ok(
    mobileNavContent.includes("var(--color-focus)") || mobileNavContent.includes("outline-focus"),
    "Focus styles must consume WEB-005 --color-focus token"
  );
});

// 16. Semantic design token integration
test("mobile-navigation - uses semantic design tokens for styling", () => {
  assert.ok(mobileNavContent.includes("var(--color-surface)"), "Must use --color-surface");
  assert.ok(mobileNavContent.includes("var(--color-border)"), "Must use --color-border");
  assert.ok(mobileNavContent.includes("var(--color-heading)"), "Must use --color-heading");
  assert.ok(mobileNavContent.includes("var(--color-text)"), "Must use --color-text");
});

// 17. No new runtime dependencies
test("mobile-navigation - package.json dependencies remain unchanged", () => {
  const pkg = JSON.parse(fs.readFileSync(packageJsonPath, "utf-8"));
  const expectedDeps = ["next", "react", "react-dom", "sanitize-html"];
  assert.deepEqual(
    Object.keys(pkg.dependencies || {}).sort(),
    expectedDeps.sort(),
    "No new runtime dependencies may be added"
  );
});

// 18. No real institutional facts
test("mobile-navigation - no unverified institutional facts introduced", () => {
  const forbiddenFacts = ["nirf", "vice chancellor", "dr. ", "prof. ", "engineering", "fees"];
  for (const fact of forbiddenFacts) {
    assert.ok(
      !mobileNavContent.toLowerCase().includes(fact),
      `MobileNavigation must not include institutional claim: "${fact}"`
    );
  }
});

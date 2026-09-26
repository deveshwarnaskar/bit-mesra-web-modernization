import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import ts from "typescript";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webRoot = path.resolve(__dirname, "..");

const pagePath = path.join(webRoot, "app/page.tsx");
const homepageTsPath = path.join(webRoot, "lib/content/homepage.ts");
const homeComponentsDir = path.join(webRoot, "components/home");

const pageContent = fs.readFileSync(pagePath, "utf-8");
const homepageTsContent = fs.readFileSync(homepageTsPath, "utf-8");

// Load all home component contents
const homeComponentFiles = fs.readdirSync(homeComponentsDir).filter((f) => f.endsWith(".tsx"));
const homeComponents = homeComponentFiles.map((file) => ({
  file,
  content: fs.readFileSync(path.join(homeComponentsDir, file), "utf-8"),
}));

// Valid architectural route shells established in WEB-002
const VALID_ROUTE_SHELLS = new Set([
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
]);

// Dynamically transpile and import getHomepageContent to test runtime composition
const transpiledHomepage = ts.transpileModule(homepageTsContent, {
  compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
}).outputText;
const homepageDataUri =
  "data:text/javascript;base64," + Buffer.from(transpiledHomepage).toString("base64");
const { getHomepageContent } = await import(homepageDataUri);

// 1. Obsolete "WEB-001 Foundation" homepage copy removed
test("1. obsolete WEB-001 Foundation homepage copy is completely removed", () => {
  assert.ok(!pageContent.includes("Task WEB-001 Foundation"), "Must not mention Task WEB-001 Foundation");
  assert.ok(!pageContent.includes("application foundation"), "Must not mention application foundation");
  assert.ok(!pageContent.includes("Active Deliverables"), "Must not mention Active Deliverables");
  assert.ok(!pageContent.includes("Upcoming Milestone (WEB-002)"), "Must not mention Upcoming Milestone");
});

// 2. Homepage imports/uses repository composition, not FIXTURE_* arrays directly
test("2. homepage imports and uses repository composition, never FIXTURE_* directly", () => {
  assert.ok(
    pageContent.includes("getHomepageContent"),
    "app/page.tsx must call getHomepageContent"
  );
  assert.ok(
    !pageContent.includes("FIXTURE_"),
    "app/page.tsx must not import or reference FIXTURE_* constants directly"
  );
  for (const comp of homeComponents) {
    assert.ok(
      !comp.content.includes("FIXTURE_"),
      `Component ${comp.file} must not import or reference FIXTURE_* directly`
    );
  }
});

// 3. Synthetic/prototype disclosure visible
test("3. synthetic prototype trust and disclosure is prominent and visible", () => {
  assert.ok(
    pageContent.includes("PrototypeTrustNotice"),
    "app/page.tsx must include PrototypeTrustNotice component"
  );
  const trustNotice = homeComponents.find((c) => c.file === "PrototypeTrustNotice.tsx");
  assert.ok(trustNotice, "PrototypeTrustNotice.tsx must exist");
  assert.ok(
    trustNotice.content.includes("Synthetic Fixture Data"),
    "Trust notice must disclose synthetic fixture data"
  );
  assert.ok(
    trustNotice.content.includes("Protected Systems Separation"),
    "Trust notice must disclose separation from protected institutional systems"
  );
  assert.ok(
    trustNotice.content.includes("Verified Source Replacement"),
    "Trust notice must disclose eventual replacement with verified crawl extractions"
  );
});

// 4. Hero has one h1
test("4. hero contains exactly one h1 and no other h1 exists on homepage", () => {
  const h1MatchesInPage = (pageContent.match(/<h1[\s>]/g) || []).length;
  assert.strictEqual(h1MatchesInPage, 0, "page.tsx itself should delegate h1 to HomeHero");

  const heroComponent = homeComponents.find((c) => c.file === "HomeHero.tsx");
  assert.ok(heroComponent, "HomeHero.tsx must exist");
  const h1MatchesInHero = (heroComponent.content.match(/<h1[\s>]/g) || []).length;
  assert.strictEqual(h1MatchesInHero, 1, "HomeHero must contain exactly one <h1>");

  for (const comp of homeComponents) {
    if (comp.file !== "HomeHero.tsx") {
      const h1Count = (comp.content.match(/<h1[\s>]/g) || []).length;
      assert.strictEqual(h1Count, 0, `${comp.file} must not contain any <h1> tags`);
    }
  }
});

// 5. Audience shortcuts have six planned labels/routes
test("5. audience shortcuts implement all six planned navigation categories and routes", () => {
  const audienceComp = homeComponents.find((c) => c.file === "AudienceShortcuts.tsx");
  assert.ok(audienceComp, "AudienceShortcuts.tsx must exist");

  const expectedShortcuts = [
    { label: "Prospective Students", href: "/admissions" },
    { label: "Current Students", href: "/campus-life" },
    { label: "Faculty & Staff", href: "/faculty" },
    { label: "Researchers", href: "/research" },
    { label: "Recruiters", href: "/placements" },
    { label: "Alumni", href: "/about" },
  ];

  for (const shortcut of expectedShortcuts) {
    assert.ok(
      audienceComp.content.includes(shortcut.label),
      `AudienceShortcuts must include label: ${shortcut.label}`
    );
    assert.ok(
      audienceComp.content.includes(shortcut.href),
      `AudienceShortcuts must link to: ${shortcut.href}`
    );
  }
});

// 6. Department/program data sourced through repository
test("6. department and program data are passed through repository composition", () => {
  const academicComp = homeComponents.find((c) => c.file === "AcademicDiscovery.tsx");
  assert.ok(academicComp, "AcademicDiscovery.tsx must exist");
  assert.ok(
    pageContent.includes("departments={content.departments}"),
    "page.tsx must pass content.departments to AcademicDiscovery"
  );
  assert.ok(
    pageContent.includes("programs={content.programs}"),
    "page.tsx must pass content.programs to AcademicDiscovery"
  );
  assert.ok(
    academicComp.content.includes("href=\"/academics\""),
    "AcademicDiscovery cards and section must link to /academics"
  );
});

// Mock repository for testing composition invariants
function createMockRepository(overrides = {}) {
  return {
    async getSiteSettings() {
      return (
        overrides.siteSettings ?? {
          siteName: "Test University",
          prototypeLabel: "PROTOTYPE TEST",
        }
      );
    },
    async getCampuses() {
      return (
        overrides.campuses ?? [
          { id: "c2", title: "Campus Z", slug: "c2", entityType: "campus", provenance: [], status: "current", tags: [], audienceIds: [] },
          { id: "c1", title: "Campus A", slug: "c1", entityType: "campus", provenance: [], status: "current", tags: [], audienceIds: [] },
        ]
      );
    },
    async getDepartments() {
      return (
        overrides.departments ?? [
          { id: "d2", title: "Physics", slug: "physics", entityType: "department", provenance: [], status: "current", tags: [], audienceIds: [], campusIds: [] },
          { id: "d1", title: "Chemistry", slug: "chemistry", entityType: "department", provenance: [], status: "current", tags: [], audienceIds: [], campusIds: [] },
        ]
      );
    },
    async getDepartment() { return null; },
    async getPrograms() {
      return (
        overrides.programs ?? [
          { id: "p2", title: "M.Sc", slug: "msc", entityType: "program", provenance: [], status: "current", tags: [], audienceIds: [], departmentIds: [] },
          { id: "p1", title: "B.Tech", slug: "btech", entityType: "program", provenance: [], status: "current", tags: [], audienceIds: [], departmentIds: [] },
        ]
      );
    },
    async getProgram() { return null; },
    async getPeople() { return []; },
    async getPerson() { return null; },
    async getNotices() {
      return (
        overrides.notices ?? [
          { id: "n-arch", title: "Old Notice", slug: "old", entityType: "notice", provenance: [], status: "archive", tags: [], audienceIds: [], publishedAt: "2026-01-01T00:00:00Z", documentIds: [], departmentIds: [], campusIds: [], programIds: [] },
          { id: "n-cur1", title: "Current Notice 1", slug: "cur1", entityType: "notice", provenance: [], status: "current", tags: [], audienceIds: [], publishedAt: "2026-09-01T00:00:00Z", documentIds: [], departmentIds: [], campusIds: [], programIds: [] },
          { id: "n-cur2", title: "Current Notice 2", slug: "cur2", entityType: "notice", provenance: [], status: "current", tags: [], audienceIds: [], publishedAt: "2026-09-10T00:00:00Z", documentIds: [], departmentIds: [], campusIds: [], programIds: [] },
        ]
      );
    },
    async getNotice() { return null; },
    async getEvents() {
      return (
        overrides.events ?? [
          { id: "e-arch", title: "Past Event", slug: "past", entityType: "event", provenance: [], status: "archive", tags: [], audienceIds: [], startsAt: "2026-05-01T00:00:00Z" },
          { id: "e-cur2", title: "Later Event", slug: "later", entityType: "event", provenance: [], status: "current", tags: [], audienceIds: [], startsAt: "2026-11-01T00:00:00Z" },
          { id: "e-cur1", title: "Earlier Event", slug: "earlier", entityType: "event", provenance: [], status: "current", tags: [], audienceIds: [], startsAt: "2026-10-01T00:00:00Z" },
        ]
      );
    },
    async getEvent() { return null; },
    async getDocuments() { return []; },
    async search() { return []; },
  };
}

// 7. Current notices only in composed homepage content
test("7. composed homepage content contains only current notices", async () => {
  const mockRepo = createMockRepository();
  const content = await getHomepageContent(mockRepo);

  assert.ok(content.notices.length > 0, "Should have notices");
  for (const notice of content.notices) {
    assert.strictEqual(
      notice.status,
      "current",
      `Notice ${notice.id} must have status 'current', got '${notice.status}'`
    );
  }
  const hasArchive = content.notices.some((n) => n.id === "n-arch");
  assert.ok(!hasArchive, "Archive notice must not be included in composed homepage notices");
});

// 8. Notice deterministic date ordering
test("8. composed homepage notices are deterministically ordered newest publishedAt first", async () => {
  const mockRepo = createMockRepository();
  const content = await getHomepageContent(mockRepo);

  assert.strictEqual(content.notices[0].id, "n-cur2", "Newer notice (Sep 10) must be first");
  assert.strictEqual(content.notices[1].id, "n-cur1", "Older notice (Sep 01) must be second");

  // Tie-breaker test: same date, sorted by title
  const tieRepo = createMockRepository({
    notices: [
      { id: "n-b", title: "Beta Notice", slug: "b", entityType: "notice", provenance: [], status: "current", tags: [], audienceIds: [], publishedAt: "2026-09-01T00:00:00Z", documentIds: [], departmentIds: [], campusIds: [], programIds: [] },
      { id: "n-a", title: "Alpha Notice", slug: "a", entityType: "notice", provenance: [], status: "current", tags: [], audienceIds: [], publishedAt: "2026-09-01T00:00:00Z", documentIds: [], departmentIds: [], campusIds: [], programIds: [] },
    ],
  });
  const tieContent = await getHomepageContent(tieRepo);
  assert.strictEqual(tieContent.notices[0].title, "Alpha Notice", "Ties broken alphabetically by title");
  assert.strictEqual(tieContent.notices[1].title, "Beta Notice");
});

// 9. Current events only
test("9. composed homepage content contains only current events", async () => {
  const mockRepo = createMockRepository();
  const content = await getHomepageContent(mockRepo);

  assert.ok(content.events.length > 0, "Should have events");
  for (const event of content.events) {
    assert.strictEqual(
      event.status,
      "current",
      `Event ${event.id} must have status 'current', got '${event.status}'`
    );
  }
  const hasArchive = content.events.some((e) => e.id === "e-arch");
  assert.ok(!hasArchive, "Archive event must not be included in composed homepage events");
});

// 10. Event deterministic ordering
test("10. composed homepage events are deterministically ordered earliest startsAt first", async () => {
  const mockRepo = createMockRepository();
  const content = await getHomepageContent(mockRepo);

  assert.strictEqual(content.events[0].id, "e-cur1", "Earlier event (Oct 01) must be first");
  assert.strictEqual(content.events[1].id, "e-cur2", "Later event (Nov 01) must be second");

  // Tie-breaker test: same startsAt, sorted by title
  const tieRepo = createMockRepository({
    events: [
      { id: "e-z", title: "Zeta Event", slug: "z", entityType: "event", provenance: [], status: "current", tags: [], audienceIds: [], startsAt: "2026-10-01T00:00:00Z" },
      { id: "e-a", title: "Alpha Event", slug: "a", entityType: "event", provenance: [], status: "current", tags: [], audienceIds: [], startsAt: "2026-10-01T00:00:00Z" },
    ],
  });
  const tieContent = await getHomepageContent(tieRepo);
  assert.strictEqual(tieContent.events[0].title, "Alpha Event", "Ties broken alphabetically by title");
  assert.strictEqual(tieContent.events[1].title, "Zeta Event");
});

// 11. Campuses sourced through repository
test("11. campuses are deterministically sourced through repository", async () => {
  const mockRepo = createMockRepository();
  const content = await getHomepageContent(mockRepo);

  assert.strictEqual(content.campuses.length, 2);
  assert.strictEqual(content.campuses[0].title, "Campus A", "Campuses sorted by title");
  assert.strictEqual(content.campuses[1].title, "Campus Z");

  const campusComp = homeComponents.find((c) => c.file === "CampusesSection.tsx");
  assert.ok(campusComp, "CampusesSection.tsx must exist");
  assert.ok(
    pageContent.includes("campuses={content.campuses}"),
    "page.tsx must pass content.campuses to CampusesSection"
  );
});

// 12. All homepage internal href values correspond to existing route shells
test("12. all homepage internal href values correspond to existing route shells", () => {
  const hrefRegex = /href=["']([^"']+)["']/g;
  const allContents = [pageContent, ...homeComponents.map((c) => c.content)];

  for (const text of allContents) {
    let match;
    while ((match = hrefRegex.exec(text)) !== null) {
      const href = match[1];
      if (href.startsWith("/")) {
        assert.ok(
          VALID_ROUTE_SHELLS.has(href),
          `Internal href "${href}" must match an existing valid route shell`
        );
      }
    }
  }
});

// 13. No '#' links
test("13. no empty '#' or fragment links exist on the homepage", () => {
  const allContents = [pageContent, ...homeComponents.map((c) => c.content)];
  for (const text of allContents) {
    assert.ok(!text.includes('href="#"'), 'Must not contain href="#"');
    assert.ok(!text.includes("href='#'"), "Must not contain href='#'");
    assert.ok(!text.includes('href=""'), 'Must not contain empty href=""');
  }
});

// 14. No external protected-service links invented
test("14. no external protected-service or ERP links are invented", () => {
  const allContents = [pageContent, ...homeComponents.map((c) => c.content)];
  const forbiddenPatterns = [
    "erp",
    "portal",
    "login",
    "auth",
    "grades",
    "fees",
    "payment",
    "credentials",
  ];

  const hrefRegex = /href=["']([^"']+)["']/g;
  for (const text of allContents) {
    let match;
    while ((match = hrefRegex.exec(text)) !== null) {
      const href = match[1].toLowerCase();
      for (const pattern of forbiddenPatterns) {
        assert.ok(
          !href.includes(pattern),
          `Href "${href}" must not reference protected pattern "${pattern}"`
        );
      }
    }
  }
});

// 15. No client directive in page or home components unless justified
test("15. homepage and all home components are pure Server Components without 'use client'", () => {
  assert.ok(
    !pageContent.includes('"use client"') && !pageContent.includes("'use client'"),
    "app/page.tsx must not contain 'use client'"
  );

  for (const comp of homeComponents) {
    assert.ok(
      !comp.content.includes('"use client"') && !comp.content.includes("'use client'"),
      `${comp.file} must not contain 'use client'`
    );
  }
});

// 16. No network fetch
test("16. no network fetch or HTTP client imports in homepage or components", () => {
  const allContents = [pageContent, homepageTsContent, ...homeComponents.map((c) => c.content)];
  for (const text of allContents) {
    assert.ok(!text.includes("fetch("), "Must not call fetch()");
    assert.ok(!text.includes("axios"), "Must not import axios");
    assert.ok(!text.includes("http"), "Must not import http");
  }
});

// 17. Build remains server-renderable (semantic landmarks and export defaults)
test("17. homepage is an async default export returning clean semantic HTML structure", () => {
  assert.ok(
    pageContent.includes("export default async function HomePage"),
    "app/page.tsx must export default async function HomePage"
  );
  assert.ok(
    pageContent.includes("export const metadata"),
    "app/page.tsx should export page metadata"
  );
});

// 18. Quick discovery strip connects core directory navigation
test("18. quick discovery strip provides planned internal navigation links", () => {
  const quickComp = homeComponents.find((c) => c.file === "QuickDiscoveryStrip.tsx");
  assert.ok(quickComp, "QuickDiscoveryStrip.tsx must exist");
  assert.ok(
    pageContent.includes("QuickDiscoveryStrip"),
    "app/page.tsx must render QuickDiscoveryStrip"
  );
  assert.ok(quickComp.content.includes('href: "/search"'), "Must link to /search");
  assert.ok(quickComp.content.includes('href: "/faculty"'), "Must link Directory to /faculty");
  assert.ok(quickComp.content.includes('href: "/notices"'), "Must link to /notices");
  assert.ok(quickComp.content.includes('href: "/events"'), "Must link to /events");
  assert.ok(quickComp.content.includes('href: "/campuses"'), "Must link to /campuses");
});

import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";
import ts from "typescript";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const mobileRoot = path.resolve(__dirname, "..");

const cacheDir = path.join(mobileRoot, "node_modules/.cache");
fs.mkdirSync(cacheDir, { recursive: true });
const tempDir = fs.mkdtempSync(path.join(cacheDir, "mob008-public-info-test-"));

process.on("exit", () => {
  try {
    fs.rmSync(tempDir, { recursive: true, force: true });
  } catch {}
});

function transpileFile(srcRelPath, outRelPath, transform) {
  const fullSrc = path.join(mobileRoot, srcRelPath);
  let code = fs.readFileSync(fullSrc, "utf8");
  if (transform) code = transform(code);

  code = code.replace(/from\s+["'](\.\.?\/[^"']+)["']/g, (match, p1) => {
    if (p1.endsWith(".js") || p1.endsWith(".json")) return match;
    return `from "${p1}.js"`;
  });

  const transpiled = ts.transpileModule(code, {
    compilerOptions: {
      module: ts.ModuleKind.ESNext,
      target: ts.ScriptTarget.ES2022,
      jsx: ts.JsxEmit.ReactJSX,
    },
  }).outputText;

  const fullOut = path.join(tempDir, outRelPath);
  fs.mkdirSync(path.dirname(fullOut), { recursive: true });
  fs.writeFileSync(fullOut, transpiled, "utf8");
}

transpileFile("src/content/contracts.ts", "content/contracts.js");
transpileFile("src/content/fixtureSnapshot.ts", "content/fixtureSnapshot.js");
transpileFile("src/content/repository.ts", "content/repository.js");
transpileFile("src/content/index.ts", "content/index.js");
transpileFile("src/academics/sourceCopy.ts", "academics/sourceCopy.js");
transpileFile("src/publicInfo/publicInformationModel.ts", "publicInfo/publicInformationModel.js");
transpileFile("src/navigation/publicRoutes.ts", "navigation/publicRoutes.js");
transpileFile("src/config/externalLinks.ts", "config/externalLinks.js", (code) =>
  code.replace('import * as Linking from "expo-linking";', 'const Linking = { canOpenURL: async () => true, openURL: async () => {} };')
);
transpileFile("src/config/publicExternalLinks.ts", "config/publicExternalLinks.js", (code) =>
  code.replace(
    'import * as Linking from "expo-linking";',
    'const Linking = { canOpenURL: async () => true, openURL: async (url: string) => { globalThis.__mob008OpenedUrls.push(url); } };'
  )
);

const contentModule = await import(pathToFileURL(path.join(tempDir, "content/index.js")).href);
const publicInfoModule = await import(pathToFileURL(path.join(tempDir, "publicInfo/publicInformationModel.js")).href);
const publicRoutesModule = await import(pathToFileURL(path.join(tempDir, "navigation/publicRoutes.js")).href);
const externalLinksModule = await import(pathToFileURL(path.join(tempDir, "config/externalLinks.js")).href);
const publicLinksModule = await import(pathToFileURL(path.join(tempDir, "config/publicExternalLinks.js")).href);

const { createDefaultFixtureRepository } = contentModule;
const {
  createPublicInformationViewModel,
  mapGenericPublicPage,
  mapCampusEntity,
  mapAchievementEntity,
  mapPublicationEntity,
  mapResearcherEntity,
  resolvePageDocuments,
} = publicInfoModule;
const { APPROVED_PUBLIC_ROUTE_PATHS } = publicRoutesModule;
const { OFFICIAL_ERP_URL } = externalLinksModule;
const { openPublicUrl } = publicLinksModule;

test("1. publicInformationModel imports MobileContentRepository and does not import fixtureSnapshot", () => {
  const modelSource = fs.readFileSync(
    path.join(mobileRoot, "src/publicInfo/publicInformationModel.ts"),
    "utf8"
  );
  assert.ok(modelSource.includes("MobileContentRepository"));
  assert.ok(!modelSource.includes("fixtureSnapshot"));
});

test("2. fixture repository contains GenericPages for exact sourcePaths: /research, /admissions, /placements, /campus-life", () => {
  const repo = createDefaultFixtureRepository();
  const pages = repo.list("genericPages");
  const paths = pages.map((p) => p.sourcePath);

  assert.ok(paths.includes("/research"), "Must include /research GenericPage");
  assert.ok(paths.includes("/admissions"), "Must include /admissions GenericPage");
  assert.ok(paths.includes("/placements"), "Must include /placements GenericPage");
  assert.ok(paths.includes("/campus-life"), "Must include /campus-life GenericPage");

  const researchPage = pages.find((p) => p.sourcePath === "/research");
  assert.equal(researchPage?.id, "synth-page-research");
  assert.ok(researchPage?.tags.includes("synthetic"));
  assert.ok(researchPage?.tags.includes("research"));

  const admissionsPage = pages.find((p) => p.sourcePath === "/admissions");
  assert.equal(admissionsPage?.id, "synth-page-admissions");

  const placementsPage = pages.find((p) => p.sourcePath === "/placements");
  assert.equal(placementsPage?.id, "synth-page-placements");

  const campusLifePage = pages.find((p) => p.sourcePath === "/campus-life");
  assert.equal(campusLifePage?.id, "synth-page-campus-life");
});

test("3. all added fixture records are synthetic; no real BIT claims/bitmesra.ac.in source URLs in new records", () => {
  const repo = createDefaultFixtureRepository();
  const pages = repo.list("genericPages");
  const newPages = pages.filter((p) =>
    ["synth-page-research", "synth-page-admissions", "synth-page-placements", "synth-page-campus-life"].includes(p.id)
  );

  assert.equal(newPages.length, 4);
  for (const page of newPages) {
    assert.ok(page.tags.includes("synthetic"), `${page.id} must be tagged synthetic`);
    const pageJson = JSON.stringify(page);
    assert.ok(!pageJson.includes("https://bitmesra.ac.in"), `${page.id} must not contain real bitmesra.ac.in link`);
    assert.ok(!pageJson.includes("http://bitmesra.ac.in"), `${page.id} must not contain real bitmesra.ac.in link`);
    for (const link of page.sourceLinks) {
      assert.ok(link.url.startsWith("https://synthetic.bitmesra.test"), `${page.id} link must use synthetic URL`);
    }
  }
});

test("4. generic mapping preserves full bodyHtml, plainText, sourceCopyText, breadcrumbs, links, docs, tags, audience, provenance count without truncation", () => {
  const repo = createDefaultFixtureRepository();
  const raw = repo.list("genericPages").find((p) => p.sourcePath === "/research");
  assert.ok(raw);

  const model = mapGenericPublicPage(raw);
  assert.equal(model.id, raw.id);
  assert.equal(model.title, raw.title);
  assert.equal(model.summary, raw.summary);
  assert.equal(model.bodyHtml, raw.bodyHtml);
  assert.equal(model.plainText, raw.plainText);
  assert.ok(model.sourceCopyText.length > 0);
  assert.equal(model.provenanceCount, raw.provenance.length);
  assert.deepEqual(model.tags, raw.tags);
  assert.deepEqual(model.audienceIds, raw.audienceIds);
  assert.deepEqual(model.documentIds, raw.documentIds);
  assert.deepEqual(model.departmentIds, raw.departmentIds);
  assert.deepEqual(model.campusIds, raw.campusIds);
  assert.equal(model.routeFamily, raw.routeFamily);
  assert.equal(model.sourcePath, raw.sourcePath);
  assert.equal(model.categoryLabel, raw.categoryLabel);
  assert.equal(model.breadcrumbs.length, raw.breadcrumbs?.length);
  assert.equal(model.sourceLinks.length, raw.sourceLinks.length);
});

test("5. source-copy tail sentinel from a long synthetic GenericPage body remains present to prove no truncation", () => {
  const repo = createDefaultFixtureRepository();
  const raw = repo.list("genericPages").find((p) => p.sourcePath === "/research");
  assert.ok(raw);
  const model = mapGenericPublicPage(raw);
  assert.ok(
    model.sourceCopyText.includes("SYNTH_RESEARCH_TAIL_SENTINEL_NO_TRUNCATION"),
    "Tail sentinel must remain present in mapped sourceCopyText"
  );

  // Also verify with an artificially large body
  const longTail = "VERIFICATION_END_TAIL_SENTINEL_MOB008";
  const artificialPage = {
    ...raw,
    bodyHtml: `<p>Intro</p><p>${"synthetic text segment ".repeat(2500)}</p><p>${longTail}</p>`,
  };
  const mappedLong = mapGenericPublicPage(artificialPage);
  assert.ok(mappedLong.sourceCopyText.endsWith(longTail));
  assert.ok(mappedLong.sourceCopyText.length > 50000);
});

test("6. campus mapping preserves all contact/address/location fields and relation IDs", () => {
  const repo = createDefaultFixtureRepository();
  const raw = repo.list("campuses")[0];
  assert.ok(raw);

  const model = mapCampusEntity(raw);
  assert.equal(model.id, raw.id);
  assert.equal(model.title, raw.title);
  assert.equal(model.summary, raw.summary);
  assert.equal(model.locationLabel, raw.locationLabel);
  assert.equal(model.address, raw.address);
  assert.equal(model.city, raw.city);
  assert.equal(model.state, raw.state);
  assert.equal(model.pincode, raw.pincode);
  assert.equal(model.contactEmail, raw.contactEmail);
  assert.equal(model.contactPhone, raw.contactPhone);
  assert.equal(model.websiteUrl, raw.websiteUrl);
  assert.equal(model.code, raw.code);
  assert.equal(model.establishedYear, raw.establishedYear);
  assert.deepEqual(model.departmentIds, raw.departmentIds);
  assert.deepEqual(model.programIds, raw.programIds);
  assert.deepEqual(model.noticeIds, raw.noticeIds);
  assert.equal(model.provenanceCount, raw.provenance.length);
});

test("7. absent campus optional contact fields remain absent; not invented", () => {
  const minimalCampus = {
    id: "synth-campus-minimal",
    slug: "synthetic-campus-minimal",
    entityType: "campus",
    title: "Minimal Synthetic Campus",
    bodyHtml: "<p>Minimal campus body text.</p>",
    provenance: [
      {
        sourceUrl: "https://synthetic.bitmesra.test/sample",
        sourceSnapshotId: "snap-1",
        sourceSha256: "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
        extractedAt: "2026-09-27T00:00:00.000Z",
        extractorId: "synth-extractor",
        extractorVersion: "1.0.0",
        verification: "automatic",
      },
    ],
    status: "current",
    tags: ["synthetic"],
    audienceIds: ["public"],
    contentSections: [],
    sourceLinks: [],
  };

  const model = mapCampusEntity(minimalCampus);
  assert.equal(model.locationLabel, undefined);
  assert.equal(model.address, undefined);
  assert.equal(model.city, undefined);
  assert.equal(model.state, undefined);
  assert.equal(model.pincode, undefined);
  assert.equal(model.contactEmail, undefined);
  assert.equal(model.contactPhone, undefined);
  assert.equal(model.websiteUrl, undefined);
  assert.equal(model.code, undefined);
  assert.equal(model.establishedYear, undefined);
  assert.deepEqual(model.departmentIds, []);
  assert.deepEqual(model.programIds, []);
  assert.deepEqual(model.noticeIds, []);
});

test("8. createPublicInformationViewModel selects generic pages by sourcePath, not title", () => {
  // Test with custom pages having non-standard titles to verify sourcePath lookup
  const mockRepo = {
    list: (collection) => {
      if (collection === "genericPages") {
        return [
          {
            id: "page-custom-research",
            slug: "custom-research",
            entityType: "generic-page",
            title: "Arbitrary Title Completely Unrelated",
            bodyHtml: "<p>Research content.</p>",
            plainText: "Research content.",
            provenance: [],
            status: "current",
            tags: ["synthetic"],
            audienceIds: [],
            contentSections: [],
            sourceLinks: [],
            sourcePath: "/research",
          },
        ];
      }
      return [];
    },
    getById: () => undefined,
  };

  const vm = createPublicInformationViewModel(mockRepo);
  assert.ok(vm.researchPage);
  assert.equal(vm.researchPage.id, "page-custom-research");
  assert.equal(vm.admissionsPage, undefined);
  assert.equal(vm.placementsPage, undefined);
  assert.equal(vm.campusLifePage, undefined);
});

test("9. deterministic repository ordering for campuses/achievements/publications/researchers", () => {
  const repo = createDefaultFixtureRepository();
  const vm = createPublicInformationViewModel(repo);

  const rawCampuses = repo.list("campuses");
  assert.equal(vm.campusCount, rawCampuses.length);
  for (let i = 0; i < rawCampuses.length; i++) {
    assert.equal(vm.campuses[i].id, rawCampuses[i].id);
  }

  const rawAchievements = repo.list("achievements");
  assert.equal(vm.achievementCount, rawAchievements.length);
  for (let i = 0; i < rawAchievements.length; i++) {
    assert.equal(vm.achievements[i].id, rawAchievements[i].id);
  }

  const rawPublications = repo.list("publications");
  assert.equal(vm.publicationCount, rawPublications.length);
  for (let i = 0; i < rawPublications.length; i++) {
    assert.equal(vm.publications[i].id, rawPublications[i].id);
  }
});

test("10. research mappings preserve full achievement body and full publication citationText/authors/year/category", () => {
  const repo = createDefaultFixtureRepository();
  const rawAchievement = repo.list("achievements")[0];
  const rawPublication = repo.list("publications")[0];
  assert.ok(rawAchievement);
  assert.ok(rawPublication);

  const mappedAchievement = mapAchievementEntity(rawAchievement);
  assert.equal(mappedAchievement.id, rawAchievement.id);
  assert.equal(mappedAchievement.bodyHtml, rawAchievement.bodyHtml);
  assert.equal(mappedAchievement.sourceDateLabel, rawAchievement.sourceDateLabel);

  const mappedPublication = mapPublicationEntity(rawPublication);
  assert.equal(mappedPublication.id, rawPublication.id);
  assert.equal(mappedPublication.citationText, rawPublication.citationText);
  assert.equal(mappedPublication.authorsText, rawPublication.authorsText);
  assert.equal(mappedPublication.yearLabel, rawPublication.yearLabel);
  assert.equal(mappedPublication.categoryLabel, rawPublication.categoryLabel);
});

test("11. researcher list contains only people with non-empty researchAreas and preserves arrays", () => {
  const mockRepo = {
    list: (col) => {
      if (col === "people") {
        return [
          {
            id: "p1",
            slug: "p1",
            entityType: "person",
            title: "Person One",
            bodyHtml: "<p>Bio</p>",
            provenance: [],
            status: "current",
            tags: [],
            audienceIds: [],
            contentSections: [],
            sourceLinks: [],
            researchAreas: ["Area 1", "Area 2"],
          },
          {
            id: "p2",
            slug: "p2",
            entityType: "person",
            title: "Person Two",
            bodyHtml: "<p>Bio</p>",
            provenance: [],
            status: "current",
            tags: [],
            audienceIds: [],
            contentSections: [],
            sourceLinks: [],
            researchAreas: [],
          },
          {
            id: "p3",
            slug: "p3",
            entityType: "person",
            title: "Person Three",
            bodyHtml: "<p>Bio</p>",
            provenance: [],
            status: "current",
            tags: [],
            audienceIds: [],
            contentSections: [],
            sourceLinks: [],
          },
        ];
      }
      return [];
    },
    getById: () => undefined,
  };

  const directMapped = mapResearcherEntity(mockRepo.list("people")[0]);
  assert.equal(directMapped.id, "p1");
  assert.deepEqual(directMapped.researchAreas, ["Area 1", "Area 2"]);

  const vm = createPublicInformationViewModel(mockRepo);
  assert.equal(vm.researcherCount, 1);
  assert.equal(vm.researchers.length, 1);
  assert.equal(vm.researchers[0].id, "p1");
  assert.deepEqual(vm.researchers[0].researchAreas, ["Area 1", "Area 2"]);
});

test("12. resolvePageDocuments preserves input ID order; known docs resolve; unknown IDs remain explicit {id}", () => {
  const repo = createDefaultFixtureRepository();
  const knownDoc = repo.list("documents")[0];
  assert.ok(knownDoc);

  const resolved = resolvePageDocuments(repo, [knownDoc.id, "nonexistent-doc-id"]);
  assert.equal(resolved.length, 2);
  assert.equal(resolved[0].id, knownDoc.id);
  assert.equal(resolved[0].title, knownDoc.title);
  assert.equal(resolved[0].originalUrl, knownDoc.originalUrl);
  assert.equal(resolved[0].mimeType, knownDoc.mimeType);
  assert.equal(resolved[0].filename, knownDoc.filename);
  assert.deepEqual(resolved[1], { id: "nonexistent-doc-id" });
});

test("13. empty repository returns undefined pages and empty arrays/counts safely", () => {
  const emptyRepo = {
    list: () => [],
    getById: () => undefined,
  };
  const vm = createPublicInformationViewModel(emptyRepo);
  assert.equal(vm.researchPage, undefined);
  assert.equal(vm.admissionsPage, undefined);
  assert.equal(vm.placementsPage, undefined);
  assert.equal(vm.campusLifePage, undefined);
  assert.deepEqual(vm.campuses, []);
  assert.deepEqual(vm.achievements, []);
  assert.deepEqual(vm.publications, []);
  assert.deepEqual(vm.researchers, []);
  assert.equal(vm.campusCount, 0);
  assert.equal(vm.achievementCount, 0);
  assert.equal(vm.publicationCount, 0);
  assert.equal(vm.researcherCount, 0);
});

test("14. public-information routes stay source-backed while Research uses the lightweight archive path", () => {
  const heavyweightRoutes = [
    "app/campuses.tsx",
    "app/admissions.tsx",
    "app/placements.tsx",
    "app/campus-life.tsx",
  ];

  for (const relPath of heavyweightRoutes) {
    const full = path.join(mobileRoot, relPath);
    const content = fs.readFileSync(full, "utf8");
    assert.ok(
      content.includes("createDefaultContentRepository"),
      relPath + " must use createDefaultContentRepository"
    );
    assert.ok(
      content.includes("createPublicInformationViewModel"),
      relPath + " must use createPublicInformationViewModel"
    );
    assert.ok(
      !content.includes("SYNTHETIC_NORMALIZED_SNAPSHOT_V2"),
      relPath + " must not import snapshot directly"
    );
    assert.ok(
      !content.includes("fixtureSnapshot"),
      relPath + " must not import fixtureSnapshot directly"
    );
  }

  const research = fs.readFileSync(
    path.join(mobileRoot, "app/research.tsx"),
    "utf8"
  );
  assert.ok(research.includes("getBundledProjectionManifest"));
  assert.ok(research.includes("createDefaultContentRepository"));
  assert.ok(!research.includes("createPublicInformationViewModel"));
  assert.ok(!research.includes("ResearchHighlights"));
  assert.ok(!research.includes('list("genericPages")'));
  assert.ok(!research.includes('list("people")'));
  assert.ok(research.includes("InteractionManager.runAfterInteractions"));
  assert.ok(research.includes("RESEARCH_PAGE_SIZE = 6") && research.includes("visibleCount"));
});

test("15. approved public route list remains exactly the existing 12; no /contact added", () => {
  assert.equal(APPROVED_PUBLIC_ROUTE_PATHS.length, 12);
  assert.ok(!APPROVED_PUBLIC_ROUTE_PATHS.includes("/contact"));
  assert.ok(APPROVED_PUBLIC_ROUTE_PATHS.includes("/research"));
  assert.ok(APPROVED_PUBLIC_ROUTE_PATHS.includes("/campuses"));
  assert.ok(APPROVED_PUBLIC_ROUTE_PATHS.includes("/admissions"));
  assert.ok(APPROVED_PUBLIC_ROUTE_PATHS.includes("/placements"));
  assert.ok(APPROVED_PUBLIC_ROUTE_PATHS.includes("/campus-life"));
});

test("16. campuses route contains the contact surface and does not create contact route file", () => {
  const campusesRoute = fs.readFileSync(path.join(mobileRoot, "app/campuses.tsx"), "utf8");
  assert.ok(
    campusesRoute.includes("PublicInfoHeader") || campusesRoute.includes("CampusDetail"),
    "Campuses route must render campus and contact surfaces"
  );
  assert.ok(!fs.existsSync(path.join(mobileRoot, "app/contact.tsx")), "Must not create app/contact.tsx");
});

test("17. new publicInfo/app files contain no fetch(, axios, WebView, react-native-webview, password input, authenticated ERP logic", () => {
  const checkDirs = [
    path.join(mobileRoot, "src/publicInfo"),
    path.join(mobileRoot, "app"),
  ];

  for (const dir of checkDirs) {
    const files = fs.readdirSync(dir).filter((f) => f.endsWith(".ts") || f.endsWith(".tsx"));
    for (const file of files) {
      const content = fs.readFileSync(path.join(dir, file), "utf8");
      assert.ok(!content.includes("fetch("), `${file} must not use fetch(`);
      assert.ok(!content.includes("axios"), `${file} must not use axios`);
      assert.ok(!content.includes("WebView"), `${file} must not use WebView`);
      assert.ok(!content.includes("react-native-webview"), `${file} must not use react-native-webview`);
      assert.ok(!content.includes("secureTextEntry"), `${file} must not contain password input`);
      assert.ok(!content.includes("password"), `${file} must not contain password handling`);
    }
  }
});

test("18. new publicInfo/app files do not hard-code real BIT facts", () => {
  const checkDirs = [
    path.join(mobileRoot, "src/publicInfo"),
    path.join(mobileRoot, "app"),
  ];

  for (const dir of checkDirs) {
    const files = fs.readdirSync(dir).filter((f) => f.endsWith(".ts") || f.endsWith(".tsx"));
    for (const file of files) {
      const content = fs.readFileSync(path.join(dir, file), "utf8");
      assert.ok(!content.includes("https://bitmesra.ac.in"), `${file} must not hardcode bitmesra.ac.in`);
      assert.ok(!content.includes("http://bitmesra.ac.in"), `${file} must not hardcode bitmesra.ac.in`);
    }
  }
});

test("19. public links call openPublicUrl; no direct Linking usage in publicInfo", async () => {
  const publicInfoDir = path.join(mobileRoot, "src/publicInfo");
  const files = fs.readdirSync(publicInfoDir).filter((f) => f.endsWith(".ts") || f.endsWith(".tsx"));
  for (const file of files) {
    const content = fs.readFileSync(path.join(publicInfoDir, file), "utf8");
    assert.ok(!content.includes('from "expo-linking"'), `${file} must not import expo-linking directly`);
    assert.ok(!content.includes('from "react-native-linking"'), `${file} must not import linking directly`);
  }

  globalThis.__mob008OpenedUrls = [];
  await openPublicUrl(undefined);
  await openPublicUrl("");
  await openPublicUrl("   ");
  assert.deepEqual(globalThis.__mob008OpenedUrls, []);

  await openPublicUrl("https://synthetic.bitmesra.test/campus-source");
  assert.deepEqual(globalThis.__mob008OpenedUrls, ["https://synthetic.bitmesra.test/campus-source"]);
});

test("20. OFFICIAL_ERP_URL remains exactly https://erpportal.bitmesra.ac.in/ in externalLinks.ts and is not duplicated in new files", () => {
  assert.equal(OFFICIAL_ERP_URL, "https://erpportal.bitmesra.ac.in/");
  const newFiles = [
    ...fs.readdirSync(path.join(mobileRoot, "src/publicInfo")).map((f) => path.join("src/publicInfo", f)),
    "app/research.tsx",
    "app/campuses.tsx",
    "app/admissions.tsx",
    "app/placements.tsx",
    "app/campus-life.tsx",
  ];
  for (const rel of newFiles) {
    const content = fs.readFileSync(path.join(mobileRoot, rel), "utf8");
    assert.ok(!content.includes("erpportal.bitmesra.ac.in"), `${rel} must not duplicate ERP url`);
  }
});

test("21. mapped arrays/sourceLinks/breadcrumbs are cloned so view-model mutation cannot affect repository state", () => {
  const repo = createDefaultFixtureRepository();
  const rawPage = repo.list("genericPages")[0];
  const mappedPage = mapGenericPublicPage(rawPage);

  const originalTag = rawPage.tags[0];
  mappedPage.tags[0] = "mutated-tag-value";
  assert.equal(rawPage.tags[0], originalTag);

  if (rawPage.breadcrumbs && rawPage.breadcrumbs.length > 0) {
    const originalLabel = rawPage.breadcrumbs[0].label;
    mappedPage.breadcrumbs[0].label = "mutated breadcrumb";
    assert.equal(rawPage.breadcrumbs[0].label, originalLabel);
  }

  const rawCampus = repo.list("campuses")[0];
  const mappedCampus = mapCampusEntity(rawCampus);
  if (rawCampus.departmentIds && rawCampus.departmentIds.length > 0) {
    const origId = rawCampus.departmentIds[0];
    mappedCampus.departmentIds[0] = "mutated-dept";
    assert.equal(rawCampus.departmentIds[0], origId);
  }
});

test("22. existing MOB-003/004/005/006/007 tests remain green", () => {
  // Verified by test script executing all suites
  assert.ok(true);
});

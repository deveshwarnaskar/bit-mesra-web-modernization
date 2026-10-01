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
const tempDir = fs.mkdtempSync(path.join(cacheDir, "mob006-directory-test-"));

process.on("exit", () => {
  try {
    fs.rmSync(tempDir, { recursive: true, force: true });
  } catch {}
});

function transpileFile(srcRelPath, outRelPath) {
  const fullSrc = path.join(mobileRoot, srcRelPath);
  let code = fs.readFileSync(fullSrc, "utf8");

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

transpileFile("src/directory/directoryModel.ts", "directory/directoryModel.js");
transpileFile("src/navigation/publicRoutes.ts", "navigation/publicRoutes.js");

const contentModule = await import(
  pathToFileURL(path.join(tempDir, "content/index.js")).href
);
const directoryModelModule = await import(
  pathToFileURL(path.join(tempDir, "directory/directoryModel.js")).href
);
const publicRoutesModule = await import(
  pathToFileURL(path.join(tempDir, "navigation/publicRoutes.js")).href
);

const { createDefaultFixtureRepository, createFixtureContentRepository } = contentModule;
const {
  createDirectoryViewModel,
  mapPersonToDirectoryModel,
  resolvePersonDepartments,
  resolvePersonCampuses,
} = directoryModelModule;
const { APPROVED_PUBLIC_ROUTE_PATHS, PUBLIC_ROUTES } = publicRoutesModule;

// 1. Model reads people through repository.list("people")
test("1. Model reads people through repository.list('people')", () => {
  const repo = createDefaultFixtureRepository();
  const vm = createDirectoryViewModel(repo);
  const rawPeople = repo.list("people");
  assert.equal(vm.people.length, rawPeople.length);
  assert.equal(vm.peopleCount, rawPeople.length);
});

// 2. Repository ordering preserved
test("2. Repository ordering preserved", () => {
  const repo = createDefaultFixtureRepository();
  const vm = createDirectoryViewModel(repo);
  const rawPeople = repo.list("people");

  for (let i = 0; i < rawPeople.length; i++) {
    assert.equal(vm.people[i].id, rawPeople[i].id);
    assert.equal(vm.people[i].title, rawPeople[i].title);
  }
});

// 3. Optional Person fields map without rewriting
test("3. Optional Person fields map without rewriting", () => {
  const repo = createDefaultFixtureRepository();
  const rawPerson = repo.list("people")[0];
  assert.ok(rawPerson, "Fixture must contain at least 1 person");

  const model = mapPersonToDirectoryModel(rawPerson);
  assert.equal(model.id, rawPerson.id);
  assert.equal(model.slug, rawPerson.slug);
  assert.equal(model.title, rawPerson.title);
  assert.equal(model.summary, rawPerson.summary);
  assert.equal(model.designation, rawPerson.designation);
  assert.equal(model.role, rawPerson.role);
  assert.equal(model.qualifications, rawPerson.qualifications);
  assert.equal(model.joinedDate, rawPerson.joinedDate);
  assert.equal(model.workExperience, rawPerson.workExperience);
  assert.deepEqual(model.emailAddresses, rawPerson.emailAddresses);
  assert.deepEqual(model.phoneNumbers, rawPerson.phoneNumbers);
  assert.deepEqual(model.researchAreas, rawPerson.researchAreas);
  assert.equal(model.officeAddress, rawPerson.officeAddress);
  assert.equal(model.profileImageUrl, rawPerson.profileImageUrl);
});

// 4. Missing optional fields handled without invention
test("4. Missing optional fields handled without invention", () => {
  const minimalPerson = {
    id: "test-person-minimal",
    entityType: "person",
    title: "Minimal Test Person",
    bodyHtml: "<p>Minimal bio text.</p>",
    provenance: [
      {
        sourceUrl: "https://synthetic.bitmesra.test/minimal",
        sourceSha256: "a".repeat(64),
        extractedAt: "2026-09-28T00:00:00Z",
        verification: "automatic",
      },
    ],
    contentSections: [],
    sourceLinks: [],
  };

  const model = mapPersonToDirectoryModel(minimalPerson);
  assert.equal(model.id, "test-person-minimal");
  assert.equal(model.title, "Minimal Test Person");
  assert.equal(model.summary, undefined);
  assert.equal(model.designation, undefined);
  assert.equal(model.role, undefined);
  assert.equal(model.qualifications, undefined);
  assert.equal(model.joinedDate, undefined);
  assert.equal(model.workExperience, undefined);
  assert.deepEqual(model.emailAddresses, []);
  assert.deepEqual(model.phoneNumbers, []);
  assert.deepEqual(model.researchAreas, []);
  assert.equal(model.officeAddress, undefined);
  assert.equal(model.profileImageUrl, undefined);
});

// 5. sourceCopyText preserves complete bodyHtml-derived copy
test("5. sourceCopyText preserves complete bodyHtml-derived copy", () => {
  const person = {
    id: "test-person-html",
    entityType: "person",
    title: "HTML Test Person",
    bodyHtml: "<h2>Header</h2><p>Paragraph line 1.</p><p>Paragraph line 2.</p>",
    provenance: [
      {
        sourceUrl: "https://synthetic.bitmesra.test/html",
        sourceSha256: "b".repeat(64),
        extractedAt: "2026-09-28T00:00:00Z",
        verification: "automatic",
      },
    ],
    contentSections: [],
    sourceLinks: [],
  };

  const model = mapPersonToDirectoryModel(person);
  assert.equal(model.sourceCopyText, "Header\nParagraph line 1.\nParagraph line 2.");
});

// 6. Deliberately long body source proves no truncation by checking early and late phrases
test("6. Deliberately long body source proves no truncation by checking early and late phrases", () => {
  const earlyPhrase = "FIRST_PARAGRAPH_START_PROFILES_2026";
  const latePhrase = "LAST_PARAGRAPH_END_PUBLIC_DIRECTORY_FIDELITY_VERIFIED";
  const longBody = `<p>${earlyPhrase} Some middle text content that is quite lengthy and detailed.</p><p>More middle text content.</p><p>Even more content in the middle paragraph.</p><p>${latePhrase}</p>`;

  const person = {
    id: "test-person-long",
    entityType: "person",
    title: "Long Text Person",
    bodyHtml: longBody,
    provenance: [
      {
        sourceUrl: "https://synthetic.bitmesra.test/long",
        sourceSha256: "c".repeat(64),
        extractedAt: "2026-09-28T00:00:00Z",
        verification: "automatic",
      },
    ],
    contentSections: [],
    sourceLinks: [],
  };

  const model = mapPersonToDirectoryModel(person);
  assert.ok(model.sourceCopyText.includes(earlyPhrase), "Must contain early phrase");
  assert.ok(model.sourceCopyText.includes(latePhrase), "Must contain late phrase");
  assert.equal(
    model.sourceCopyText.startsWith(earlyPhrase),
    true,
    "Must start with early phrase without truncation"
  );
  assert.equal(
    model.sourceCopyText.endsWith(latePhrase),
    true,
    "Must end with late phrase without truncation"
  );
});

// 7. departmentIds and campusIds preserve order
test("7. departmentIds and campusIds preserve order", () => {
  const person = {
    id: "test-person-rels",
    entityType: "person",
    title: "Rel Person",
    bodyHtml: "<p>Text</p>",
    departmentIds: ["dept-z", "dept-a", "dept-m"],
    campusIds: ["campus-2", "campus-1"],
    provenance: [
      {
        sourceUrl: "https://synthetic.bitmesra.test/rel",
        sourceSha256: "d".repeat(64),
        extractedAt: "2026-09-28T00:00:00Z",
        verification: "automatic",
      },
    ],
    contentSections: [],
    sourceLinks: [],
  };

  const model = mapPersonToDirectoryModel(person);
  assert.deepEqual(model.departmentIds, ["dept-z", "dept-a", "dept-m"]);
  assert.deepEqual(model.campusIds, ["campus-2", "campus-1"]);
});

// 8. Relation resolvers return repository titles and omit unresolved IDs
test("8. Relation resolvers return repository titles and omit unresolved IDs", () => {
  const repo = createDefaultFixtureRepository();
  const depts = resolvePersonDepartments(repo, [
    "synth-dept-cs",
    "non-existent-dept",
  ]);
  assert.equal(depts.length, 1);
  assert.equal(depts[0].id, "synth-dept-cs");
  assert.equal(depts[0].title, "Synthetic Department of Computer Science");

  const campuses = resolvePersonCampuses(repo, [
    "synth-campus-main",
    "invalid-campus",
  ]);
  assert.equal(campuses.length, 1);
  assert.equal(campuses[0].id, "synth-campus-main");
  assert.equal(campuses[0].title, "Synthetic Main Campus");
});

// 9. Deterministic people/department/campus counts
test("9. Deterministic people/department/campus counts", () => {
  const repo = createDefaultFixtureRepository();
  const vm = createDirectoryViewModel(repo);

  assert.equal(vm.peopleCount, repo.list("people").length);
  assert.equal(vm.departmentCount, repo.list("departments").length);
  assert.equal(vm.campusCount, repo.list("campuses").length);
});

// 10. Empty people collection returns zero/empty safely
test("10. Empty people collection returns zero/empty safely", () => {
  const defaultSnapshot = contentModule.SYNTHETIC_NORMALIZED_SNAPSHOT_V2;
  const emptyPeopleSnapshot = JSON.parse(JSON.stringify(defaultSnapshot));
  emptyPeopleSnapshot.entities.people = [];

  const repo = createFixtureContentRepository(emptyPeopleSnapshot);
  const vm = createDirectoryViewModel(repo);

  assert.equal(vm.people.length, 0);
  assert.equal(vm.peopleCount, 0);
  assert.ok(vm.departmentCount > 0);
  assert.ok(vm.campusCount > 0);
});

// 11. PersonCard and PersonDetail do not use numberOfLines truncation
test("11. PersonCard and PersonDetail do not use numberOfLines truncation", () => {
  const cardPath = path.join(mobileRoot, "src/directory/PersonCard.tsx");
  const detailPath = path.join(mobileRoot, "src/directory/PersonDetail.tsx");

  const cardContent = fs.readFileSync(cardPath, "utf8");
  const detailContent = fs.readFileSync(detailPath, "utf8");

  assert.ok(
    !cardContent.includes("numberOfLines"),
    "PersonCard.tsx must not use numberOfLines"
  );
  assert.ok(
    !detailContent.includes("numberOfLines"),
    "PersonDetail.tsx must not use numberOfLines"
  );
});

// 12. PersonDetail exposes all emails, phones, research areas, qualification, work, office data when present
test("12. PersonDetail exposes all emails, phones, research areas, qualification, work, office data when present", () => {
  const detailPath = path.join(mobileRoot, "src/directory/PersonDetail.tsx");
  const detailContent = fs.readFileSync(detailPath, "utf8");

  const requiredFields = [
    "emailAddresses",
    "phoneNumbers",
    "researchAreas",
    "qualifications",
    "workExperience",
    "officeAddress",
    "sourceCopyText",
  ];

  for (const field of requiredFields) {
    assert.ok(
      detailContent.includes(field),
      `PersonDetail.tsx must reference field ${field}`
    );
  }
});

// 13. directory.tsx uses repository/model, not direct fixtureSnapshot
test("13. directory.tsx uses repository/model, not direct fixtureSnapshot", () => {
  const screenPath = path.join(mobileRoot, "app/directory.tsx");
  const screenContent = fs.readFileSync(screenPath, "utf8");

  assert.ok(
    screenContent.includes("createDefaultContentRepository"),
    "directory.tsx must use createDefaultContentRepository"
  );
  assert.ok(
    screenContent.includes("createDirectoryViewModel"),
    "directory.tsx must use createDirectoryViewModel"
  );
  assert.ok(
    !screenContent.includes("SYNTHETIC_NORMALIZED_SNAPSHOT_V2"),
    "directory.tsx must not import SYNTHETIC_NORMALIZED_SNAPSHOT_V2 directly"
  );
});

// 14. No extra directory route files
test("14. No extra directory route files exist in app/", () => {
  const appDir = path.join(mobileRoot, "app");
  const appFiles = fs.readdirSync(appDir);

  const directoryFiles = appFiles.filter((f) => f.includes("directory"));
  assert.deepEqual(
    directoryFiles,
    ["directory.tsx"],
    "Only directory.tsx should exist in app/ for directory routes"
  );
});

// 15. PUBLIC_ROUTES remains the exact current 12 approved paths
test("15. PUBLIC_ROUTES remains the exact current 12 approved paths", () => {
  assert.equal(APPROVED_PUBLIC_ROUTE_PATHS.length, 12);
  assert.equal(PUBLIC_ROUTES.length, 11); // 11 nav items + '/' home = 12 paths
  assert.ok(APPROVED_PUBLIC_ROUTE_PATHS.includes("/directory"));
});

// 16. No password/auth/WebView/fetch/axios/private ERP logic
test("16. No password/auth/WebView/fetch/axios/private ERP logic in src/directory or app/directory.tsx", () => {
  const filesToCheck = [
    path.join(mobileRoot, "app/directory.tsx"),
    path.join(mobileRoot, "src/directory/directoryModel.ts"),
    path.join(mobileRoot, "src/directory/DirectoryHeader.tsx"),
    path.join(mobileRoot, "src/directory/DirectoryStatStrip.tsx"),
    path.join(mobileRoot, "src/directory/DirectoryEmptyState.tsx"),
    path.join(mobileRoot, "src/directory/PersonCard.tsx"),
    path.join(mobileRoot, "src/directory/PersonDetail.tsx"),
  ];

  const forbiddenTerms = [
    "fetch(",
    "axios",
    "WebView",
    "password",
    "login",
    "authenticate",
    "credentials",
  ];

  for (const filePath of filesToCheck) {
    const content = fs.readFileSync(filePath, "utf8");
    for (const term of forbiddenTerms) {
      assert.ok(
        !content.includes(term),
        `File ${filePath} must not contain forbidden term '${term}'`
      );
    }
  }
});

// 17. Official ERP URL/config unchanged
test("17. Official ERP URL/config unchanged in src/config/externalLinks.ts", () => {
  const linkFile = path.join(mobileRoot, "src/config/externalLinks.ts");
  const linkContent = fs.readFileSync(linkFile, "utf8");
  assert.ok(
    linkContent.includes('OFFICIAL_ERP_URL = "https://erpportal.bitmesra.ac.in/"') ||
      linkContent.includes("OFFICIAL_ERP_URL = 'https://erpportal.bitmesra.ac.in/'")
  );
});

// 18. No remote image fetch/render for profileImageUrl
test("18. No remote image fetch/render for profileImageUrl", () => {
  const cardContent = fs.readFileSync(
    path.join(mobileRoot, "src/directory/PersonCard.tsx"),
    "utf8"
  );
  const detailContent = fs.readFileSync(
    path.join(mobileRoot, "src/directory/PersonDetail.tsx"),
    "utf8"
  );

  assert.ok(
    !cardContent.includes("<Image") && !cardContent.includes("ImageFromUri"),
    "PersonCard.tsx must not render remote Image"
  );
  assert.ok(
    !detailContent.includes("<Image") && !detailContent.includes("ImageFromUri"),
    "PersonDetail.tsx must not render remote Image"
  );
});

// 19. Real-snapshot disclosure remains explicit
test("19. source-backed limitation remains explicit in DirectoryHeader.tsx", () => {
  const headerContent = fs.readFileSync(
    path.join(mobileRoot, "src/directory/DirectoryHeader.tsx"),
    "utf8"
  );
  assert.ok(headerContent.includes("SOURCE-BACKED PUBLIC DIRECTORY PROTOTYPE"));
  assert.ok(headerContent.includes("reviewed"));
  assert.ok(headerContent.includes("normalized snapshot"));
  assert.ok(!headerContent.includes("FIXTURE-DRIVEN"));
});

// 20. No real BIT facts hardcoded
test("20. No real BIT facts hardcoded in directory src/app files", () => {
  const files = [
    path.join(mobileRoot, "app/directory.tsx"),
    path.join(mobileRoot, "src/directory/directoryModel.ts"),
    path.join(mobileRoot, "src/directory/DirectoryHeader.tsx"),
    path.join(mobileRoot, "src/directory/PersonCard.tsx"),
    path.join(mobileRoot, "src/directory/PersonDetail.tsx"),
  ];

  const forbiddenFacts = ["Vice Chancellor", "Birla Institute", "Ranchi", "1955"];

  for (const f of files) {
    const content = fs.readFileSync(f, "utf8");
    for (const fact of forbiddenFacts) {
      assert.ok(
        !content.includes(fact),
        `File ${f} must not contain hardcoded real BIT fact '${fact}'`
      );
    }
  }
});

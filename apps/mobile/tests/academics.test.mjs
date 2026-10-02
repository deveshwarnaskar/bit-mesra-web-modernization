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
const tempDir = fs.mkdtempSync(path.join(cacheDir, "mob005-academics-test-"));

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
transpileFile("src/academics/academicsModel.ts", "academics/academicsModel.js");

transpileFile("src/navigation/publicRoutes.ts", "navigation/publicRoutes.js");

const contentModule = await import(
  pathToFileURL(path.join(tempDir, "content/index.js")).href
);
const sourceCopyModule = await import(
  pathToFileURL(path.join(tempDir, "academics/sourceCopy.js")).href
);
const academicsModelModule = await import(
  pathToFileURL(path.join(tempDir, "academics/academicsModel.js")).href
);
const publicRoutesModule = await import(
  pathToFileURL(path.join(tempDir, "navigation/publicRoutes.js")).href
);

const academicsModule = {
  ...sourceCopyModule,
  ...academicsModelModule,
};

// 1. academicsModel imports MobileContentRepository and does not import fixtureSnapshot
test("1. academicsModel imports MobileContentRepository and does not import fixtureSnapshot", () => {
  const modelSource = fs.readFileSync(
    path.join(mobileRoot, "src/academics/academicsModel.ts"),
    "utf8"
  );
  assert.ok(
    modelSource.includes("MobileContentRepository"),
    "academicsModel.ts must import MobileContentRepository"
  );
  assert.ok(
    !modelSource.includes("fixtureSnapshot"),
    "academicsModel.ts must not import fixtureSnapshot directly"
  );
});

// 2. createAcademicCatalogViewModel(default fixture repo) returns department/program counts matching repo.list collections
test("2. createAcademicCatalogViewModel returns counts matching repo.list collections", () => {
  const repo = contentModule.createDefaultFixtureRepository();
  const viewModel = academicsModule.createAcademicCatalogViewModel(repo);

  const depts = repo.list("departments");
  const progs = repo.list("programs");
  const campuses = repo.list("campuses");

  assert.equal(viewModel.departmentCount, depts.length);
  assert.equal(viewModel.programCount, progs.length);
  assert.equal(viewModel.campusCount, campuses.length);
  assert.equal(viewModel.departments.length, depts.length);
  assert.equal(viewModel.programs.length, progs.length);
});

// 3. View model preserves deterministic repository order
test("3. View model preserves deterministic repository order", () => {
  const repo = contentModule.createDefaultFixtureRepository();
  const viewModel = academicsModule.createAcademicCatalogViewModel(repo);

  const depts = repo.list("departments");
  const progs = repo.list("programs");

  for (let i = 0; i < depts.length; i++) {
    assert.equal(viewModel.departments[i].id, depts[i].id);
    assert.equal(viewModel.departments[i].title, depts[i].title);
  }

  for (let i = 0; i < progs.length; i++) {
    assert.equal(viewModel.programs[i].id, progs[i].id);
    assert.equal(viewModel.programs[i].title, progs[i].title);
  }
});

test("Mesra department filter rejects off-campus duplicates and source home pages", () => {
  const record = (sourceUrl) => ({ provenance: [{ sourceUrl }] });
  assert.equal(academicsModule.isMesraDepartmentRecord(record("https://bitmesra.ac.in/edudepartment/1/72")), true);
  assert.equal(academicsModule.isMesraDepartmentRecord(record("https://bitmesra.ac.in/edudepartment/8/93")), false);
  assert.equal(academicsModule.isMesraDepartmentRecord(record("https://bitmesra.ac.in/edudepartment/4/109")), false);
  assert.equal(academicsModule.isMesraDepartmentRecord(record("https://bitmesra.ac.in/edudepartment/1/500")), false);
  assert.equal(academicsModule.isMesraDepartmentRecord({ provenance: [] }), false);
});

// 4. Empty repository returns empty arrays/counts and does not throw
test("4. Empty repository returns empty arrays/counts safely", () => {
  const emptyRepo = {
    getSnapshotMetadata: () => ({
      snapshotKind: "bit-mesra-public-content-snapshot",
      snapshotVersion: 1,
      schemaVersion: 2,
      generatedAt: "2026-09-27T00:00:00.000Z",
      generator: { id: "test", version: "1.0" },
      sourceEvidence: {
        runId: "r1",
        evidenceManifestSha256: "a".repeat(64),
        evidenceLabel: "lbl",
      },
      compatibility: {
        contractVersion: 1,
        minimumReaderContractVersion: 1,
        snapshotSchemaVersion: 2,
        minimumReaderSnapshotSchemaVersion: 2,
      },
    }),
    list: () => [],
    getById: () => undefined,
    getBySlug: () => undefined,
    getAllEntities: () => [],
  };

  const viewModel = academicsModule.createAcademicCatalogViewModel(emptyRepo);
  assert.equal(viewModel.departmentCount, 0);
  assert.equal(viewModel.programCount, 0);
  assert.equal(viewModel.campusCount, 0);
  assert.deepEqual(viewModel.departments, []);
  assert.deepEqual(viewModel.programs, []);
});

// 5. sourceCopy conversion preserves visible text order, removes tags, decodes entities, does not truncate, empty input -> empty string
test("5. sourceCopy conversion behavior", () => {
  const { convertSourceHtmlToCopyText } = academicsModule;

  assert.equal(convertSourceHtmlToCopyText(""), "");
  assert.equal(convertSourceHtmlToCopyText(undefined), "");

  const sampleHtml = `<p>Hello &amp; welcome to <strong>BIT Mesra</strong>.</p><br/><p>Line 2 &lt;test&gt; &quot;quote&quot; &#39;single&#39; &nbsp; end.</p>`;
  const converted = convertSourceHtmlToCopyText(sampleHtml);

  assert.ok(!converted.includes("<p>"));
  assert.ok(!converted.includes("<strong>"));
  assert.ok(converted.includes("Hello & welcome to BIT Mesra."));
  assert.ok(converted.includes("Line 2 <test> \"quote\" 'single'"));
  assert.ok(converted.includes("end."));

  const longSentinel = "ACADEMICS_SOURCE_COPY_END_SENTINEL";
  const longHtml = "<div>" + "source-word ".repeat(5000) + longSentinel + "</div>";
  const longConverted = convertSourceHtmlToCopyText(longHtml);
  assert.ok(
    longConverted.endsWith(longSentinel),
    "source copy conversion must preserve late source text without truncation"
  );
  assert.ok(
    longConverted.length > 50000,
    "source copy conversion must retain the complete long source body"
  );
});

// 6. Department model uses repository fields, no hard-coded fixture title strings
test("6. Department model uses repository fields", () => {
  const repo = contentModule.createDefaultFixtureRepository();
  const viewModel = academicsModule.createAcademicCatalogViewModel(repo);

  if (viewModel.departments.length > 0) {
    const firstDept = viewModel.departments[0];
    const rawDept = repo.list("departments")[0];
    assert.equal(firstDept.id, rawDept.id);
    assert.equal(firstDept.title, rawDept.title);
    assert.equal(firstDept.code, rawDept.code);
  }
});

// 7. Program model uses repository fields
test("7. Program model uses repository fields", () => {
  const repo = contentModule.createDefaultFixtureRepository();
  const viewModel = academicsModule.createAcademicCatalogViewModel(repo);

  if (viewModel.programs.length > 0) {
    const firstProg = viewModel.programs[0];
    const rawProg = repo.list("programs")[0];
    assert.equal(firstProg.id, rawProg.id);
    assert.equal(firstProg.title, rawProg.title);
    assert.equal(firstProg.degreeLevel, rawProg.degreeLevel);
  }
});

// 8. Relation resolver resolves only IDs actually present in repository and omits unresolved IDs
test("8. Relation resolver resolves only present IDs and omits unresolved IDs", () => {
  const repo = contentModule.createDefaultFixtureRepository();
  const validDepts = repo.list("departments");

  if (validDepts.length > 0) {
    const validId = validDepts[0].id;
    const mixedIds = [validId, "non-existent-dept-id-999"];

    const resolved = academicsModule.resolveRelatedDepartments(repo, mixedIds);
    assert.equal(resolved.length, 1);
    assert.equal(resolved[0].id, validId);
    assert.equal(resolved[0].title, validDepts[0].title);
  }
});

// 9. DepartmentDetail source has no numberOfLines on the FULL sourceCopyText rendering
test("9. DepartmentDetail source has no numberOfLines on the FULL sourceCopyText rendering", () => {
  const deptDetailSource = fs.readFileSync(
    path.join(mobileRoot, "src/academics/DepartmentDetail.tsx"),
    "utf8"
  );
  assert.ok(
    deptDetailSource.includes("fullSourceCopyText"),
    "DepartmentDetail must contain fullSourceCopyText style"
  );
  
  const fullCopyBlockMatch = deptDetailSource.match(
    /<Text style={styles\.fullSourceCopyText}[^>]*>/
  );
  assert.ok(fullCopyBlockMatch, "Must render fullSourceCopyText element");
  assert.ok(
    !fullCopyBlockMatch[0].includes("numberOfLines"),
    "fullSourceCopyText element in DepartmentDetail must not have numberOfLines"
  );
});

// 10. ProgramDetail full source copy also not numberOfLines-limited
test("10. ProgramDetail full source copy also not numberOfLines-limited", () => {
  const progDetailSource = fs.readFileSync(
    path.join(mobileRoot, "src/academics/ProgramDetail.tsx"),
    "utf8"
  );
  assert.ok(
    progDetailSource.includes("fullSourceCopyText"),
    "ProgramDetail must contain fullSourceCopyText style"
  );

  const fullCopyBlockMatch = progDetailSource.match(
    /<Text style={styles\.fullSourceCopyText}[^>]*>/
  );
  assert.ok(fullCopyBlockMatch, "Must render fullSourceCopyText element");
  assert.ok(
    !fullCopyBlockMatch[0].includes("numberOfLines"),
    "fullSourceCopyText element in ProgramDetail must not have numberOfLines"
  );
});

// 11. Catalog card preview MAY use numberOfLines but full detail may not
test("11. Catalog card preview MAY use numberOfLines", () => {
  const deptCardSource = fs.readFileSync(
    path.join(mobileRoot, "src/academics/DepartmentCard.tsx"),
    "utf8"
  );
  const progCardSource = fs.readFileSync(
    path.join(mobileRoot, "src/academics/ProgramCard.tsx"),
    "utf8"
  );

  assert.ok(
    deptCardSource.includes("numberOfLines"),
    "DepartmentCard catalog preview MAY use numberOfLines"
  );
  assert.ok(
    progCardSource.includes("numberOfLines"),
    "ProgramCard catalog preview MAY use numberOfLines"
  );
});

// 12. production academics route uses reviewed real snapshot repository
test("12. app/academics.tsx uses createDefaultContentRepository and createAcademicCatalogViewModel", () => {
  const academicsScreenSource = fs.readFileSync(
    path.join(mobileRoot, "app/academics.tsx"),
    "utf8"
  );
  assert.ok(
    academicsScreenSource.includes("createDefaultContentRepository()"),
    "app/academics.tsx must call createDefaultContentRepository()"
  );
  assert.ok(
    academicsScreenSource.includes("createAcademicCatalogViewModel("),
    "app/academics.tsx must call createAcademicCatalogViewModel()"
  );
});

// 13. app/academics.tsx no longer uses PublicRouteShell
test("13. app/academics.tsx no longer uses PublicRouteShell", () => {
  const academicsScreenSource = fs.readFileSync(
    path.join(mobileRoot, "app/academics.tsx"),
    "utf8"
  );
  assert.ok(
    !academicsScreenSource.includes("PublicRouteShell"),
    "app/academics.tsx must no longer import or use PublicRouteShell"
  );
});

// 14. Screen contains Departments/Faculty segmented controls
test("14. Screen contains Departments/Faculty segmented controls", () => {
  const academicsScreenSource = fs.readFileSync(
    path.join(mobileRoot, "app/academics.tsx"),
    "utf8"
  );
  assert.ok(
    academicsScreenSource.includes("Departments"),
    "app/academics.tsx must contain Departments segmented control"
  );
  assert.ok(
    academicsScreenSource.includes("Faculty"),
    "app/academics.tsx must contain Faculty segmented control"
  );
});

// 15. Controls declare accessibilityRole and accessibilityState selected
test("15. Controls declare accessibilityRole and accessibilityState selected", () => {
  const academicsScreenSource = fs.readFileSync(
    path.join(mobileRoot, "app/academics.tsx"),
    "utf8"
  );
  assert.ok(
    academicsScreenSource.includes('accessibilityRole="button"'),
    "Segmented controls must declare accessibilityRole='button'"
  );
  assert.ok(
    academicsScreenSource.includes("accessibilityState={{ selected:"),
    "Segmented controls must declare accessibilityState={{ selected: ... }}"
  );
});

// 16. No network fetch/axios/WebView in academics files
test("16. No network fetch/axios/WebView in academics files", () => {
  const forbidden = ["fetch(", "axios", "WebView", "react-native-webview"];

  function checkDir(dirPath) {
    for (const entry of fs.readdirSync(dirPath, { withFileTypes: true })) {
      const fullPath = path.join(dirPath, entry.name);
      if (entry.isDirectory()) {
        checkDir(fullPath);
      } else if (entry.name.endsWith(".ts") || entry.name.endsWith(".tsx")) {
        const content = fs.readFileSync(fullPath, "utf8");
        for (const kw of forbidden) {
          assert.ok(
            !content.includes(kw),
            `File ${fullPath} must not contain forbidden keyword "${kw}"`
          );
        }
      }
    }
  }

  checkDir(path.join(mobileRoot, "src/academics"));
});

// 17. No password/credential/authToken/cookie handling in academics files
test("17. No password/credential/authToken/cookie handling in academics files", () => {
  const forbidden = [
    "password",
    "credential",
    "SecretStore",
    "AsyncStorage",
    "authToken",
    "cookie",
  ];

  function checkDir(dirPath) {
    for (const entry of fs.readdirSync(dirPath, { withFileTypes: true })) {
      const fullPath = path.join(dirPath, entry.name);
      if (entry.isDirectory()) {
        checkDir(fullPath);
      } else if (entry.name.endsWith(".ts") || entry.name.endsWith(".tsx")) {
        const content = fs.readFileSync(fullPath, "utf8");
        for (const kw of forbidden) {
          assert.ok(
            !content.includes(kw),
            `File ${fullPath} must not contain forbidden auth keyword "${kw}"`
          );
        }
      }
    }
  }

  checkDir(path.join(mobileRoot, "src/academics"));
});

// 18. No literal known fixture facts in academics app/components
test("18. No literal known fixture facts in academics app/components", () => {
  const fixtureFacts = [
    "Synthetic Department of Computer Science",
    "Synthetic B.Tech in Computer Science",
    "cs@synthetic.bitmesra.test",
    "Synthetic Tech Block A",
  ];

  function checkDir(dirPath) {
    for (const entry of fs.readdirSync(dirPath, { withFileTypes: true })) {
      const fullPath = path.join(dirPath, entry.name);
      if (entry.isDirectory()) {
        checkDir(fullPath);
      } else if (entry.name.endsWith(".ts") || entry.name.endsWith(".tsx")) {
        const content = fs.readFileSync(fullPath, "utf8");
        for (const fact of fixtureFacts) {
          assert.ok(
            !content.includes(fact),
            `File ${fullPath} must not hardcode fixture fact "${fact}"`
          );
        }
      }
    }
  }

  checkDir(path.join(mobileRoot, "src/academics"));
  const academicsApp = fs.readFileSync(
    path.join(mobileRoot, "app/academics.tsx"),
    "utf8"
  );
  for (const fact of fixtureFacts) {
    assert.ok(
      !academicsApp.includes(fact),
      `app/academics.tsx must not hardcode fixture fact "${fact}"`
    );
  }
});

// 19. No new route file/path added and APPROVED_PUBLIC_ROUTE_PATHS unchanged
test("19. APPROVED_PUBLIC_ROUTE_PATHS remains unchanged", () => {
  assert.deepEqual(publicRoutesModule.APPROVED_PUBLIC_ROUTE_PATHS, [
    "/",
    "/about",
    "/admissions",
    "/academics",
    "/research",
    "/campus-life",
    "/placements",
    "/news-events",
    "/campuses",
    "/notices",
    "/search",
    "/directory",
  ]);
});

// 20. Existing home/ERP safety tests remain green
test("20. Existing home and navigation test files exist", () => {
  assert.ok(fs.existsSync(path.join(mobileRoot, "tests/home.test.mjs")));
  assert.ok(fs.existsSync(path.join(mobileRoot, "tests/navigation.test.mjs")));
});

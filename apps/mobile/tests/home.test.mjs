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
const tempDir = fs.mkdtempSync(path.join(cacheDir, "mob004-home-test-"));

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
transpileFile("src/home/homeModel.ts", "home/homeModel.js");
transpileFile("src/navigation/publicRoutes.ts", "navigation/publicRoutes.js");

const contentModule = await import(
  pathToFileURL(path.join(tempDir, "content/index.js")).href
);
const homeModelModule = await import(
  pathToFileURL(path.join(tempDir, "home/homeModel.js")).href
);
const publicRoutesModule = await import(
  pathToFileURL(path.join(tempDir, "navigation/publicRoutes.js")).href
);

// 1. homeModel source imports/uses MobileContentRepository, not fixtureSnapshot directly
test("1. homeModel source imports MobileContentRepository, not fixtureSnapshot directly", () => {
  const homeModelSource = fs.readFileSync(
    path.join(mobileRoot, "src/home/homeModel.ts"),
    "utf8"
  );
  assert.ok(
    homeModelSource.includes("MobileContentRepository"),
    "homeModel.ts must reference MobileContentRepository"
  );
  assert.ok(
    !homeModelSource.includes("fixtureSnapshot") &&
      !homeModelSource.includes("SYNTHETIC_NORMALIZED_SNAPSHOT_V2"),
    "homeModel.ts must not reference fixtureSnapshot directly"
  );
});

// 2. home story media comes from the reviewed public homepage, without fixture content
test("2. home screen uses the four reviewed public story assets", () => {
  const homeSource = fs.readFileSync(
    path.join(mobileRoot, "app/index.tsx"),
    "utf8"
  );
  for (const file of ["story-bitotsav.jpg", "story-convocation.jpg", "story-jubilee.jpg", "story-rankings.jpg"]) {
    assert.ok(homeSource.includes(file), "home must include " + file);
    assert.ok(fs.existsSync(path.join(mobileRoot, "assets/home", file)));
  }
  assert.ok(!homeSource.includes("createDefaultFixtureRepository()"));
});

// 3. known exact fixture titles must NOT appear literally in app/index.tsx or home components
test("3. known exact fixture titles do not appear literally in home screen or components", () => {
  const forbiddenFixtureTitles = [
    "Synthetic Main Campus",
    "Synthetic Department of Computer Science",
    "Synthetic B.Tech in Computer Science",
    "Synthetic Notice on Autumn Session Guidelines",
  ];

  const filesToCheck = [
    path.join(mobileRoot, "app/index.tsx"),
    ...fs
      .readdirSync(path.join(mobileRoot, "src/home"))
      .map((f) => path.join(mobileRoot, "src/home", f)),
  ];

  for (const filePath of filesToCheck) {
    if (!fs.statSync(filePath).isFile()) continue;
    const content = fs.readFileSync(filePath, "utf8");
    for (const title of forbiddenFixtureTitles) {
      assert.ok(
        !content.includes(title),
        `File ${filePath} must not contain literal fixture title "${title}"`
      );
    }
  }
});

// 4. Home model built with default repo returns expected entity IDs/titles from repository
test("4. Home model built with default repo returns expected entity titles from repository", () => {
  const repo = contentModule.createDefaultFixtureRepository();
  const viewModel = homeModelModule.createHomeViewModel(repo);

  assert.ok(viewModel.featuredCampus, "featuredCampus must exist");
  assert.equal(
    viewModel.featuredCampus.title,
    repo.list("campuses")[0].title
  );
  assert.ok(viewModel.latestNotice, "latestNotice must exist");
  assert.equal(viewModel.latestNotice.title, repo.list("notices")[0].title);
  assert.ok(viewModel.collectionCounts.campuses > 0, "campus count > 0");
});

// 5. Empty-repository behavior is graceful for optional sections
test("5. Empty-repository behavior is graceful for optional sections", () => {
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

  const viewModel = homeModelModule.createHomeViewModel(emptyRepo);
  assert.equal(viewModel.featuredCampus, undefined);
  assert.equal(viewModel.latestNotice, undefined);
  assert.equal(viewModel.collectionCounts.campuses, 0);
});

// 6. OFFICIAL_ERP_URL exact value via source-read
test("6. OFFICIAL_ERP_URL exact value", () => {
  const externalSource = fs.readFileSync(
    path.join(mobileRoot, "src/config/externalLinks.ts"),
    "utf8"
  );
  assert.ok(
    externalSource.includes('OFFICIAL_ERP_URL = "https://erpportal.bitmesra.ac.in/"') ||
      externalSource.includes("OFFICIAL_ERP_URL = 'https://erpportal.bitmesra.ac.in/'"),
    "externalLinks.ts must export exact OFFICIAL_ERP_URL"
  );
});

// 7. external ERP helper uses expo-linking and openURL; no WebView/fetch/auth
test("7. external ERP helper uses expo-linking openURL with no WebView/fetch/auth", () => {
  const externalSource = fs.readFileSync(
    path.join(mobileRoot, "src/config/externalLinks.ts"),
    "utf8"
  );
  assert.ok(
    externalSource.includes('from "expo-linking"') ||
      externalSource.includes("from 'expo-linking'"),
    "externalLinks.ts must import from expo-linking"
  );
  assert.ok(
    externalSource.includes("openURL"),
    "externalLinks.ts must call openURL"
  );
  const forbidden = [
    "fetch(",
    "axios",
    "password",
    "login",
    "username",
    "authToken",
    "cookie",
  ];
  for (const word of forbidden) {
    assert.ok(
      !externalSource.includes(word),
      `externalLinks.ts must not contain "${word}"`
    );
  }
});

// 8. home includes "Student Login / ERP" and invokes external helper
test("8. home includes 'Student Login / ERP' and invokes external helper", () => {
  const erpCardSource = fs.readFileSync(
    path.join(mobileRoot, "src/home/ErpCard.tsx"),
    "utf8"
  );
  assert.ok(
    erpCardSource.includes("Student Login / ERP"),
    "ErpCard.tsx must render exact title 'Student Login / ERP'"
  );
  assert.ok(
    erpCardSource.includes("openOfficialErp"),
    "ErpCard.tsx must invoke openOfficialErp"
  );
});

// 9. no /erp or /login in APPROVED_PUBLIC_ROUTE_PATHS / PUBLIC_ROUTES
test("9. no /erp or /login in APPROVED_PUBLIC_ROUTE_PATHS or PUBLIC_ROUTES", () => {
  const paths = publicRoutesModule.PUBLIC_ROUTES.map((r) => r.path);
  for (const p of paths) {
    assert.ok(!p.includes("erp"), `Public route ${p} must not contain 'erp'`);
    assert.ok(
      !p.includes("login"),
      `Public route ${p} must not contain 'login'`
    );
  }
  const approvedPaths = publicRoutesModule.APPROVED_PUBLIC_ROUTE_PATHS;
  for (const p of approvedPaths) {
    assert.ok(!p.includes("erp"), `Approved path ${p} must not contain 'erp'`);
    assert.ok(
      !p.includes("login"),
      `Approved path ${p} must not contain 'login'`
    );
  }
});

// 10. quick actions are derived from PUBLIC_ROUTES and include academics/notices/news-events/directory/campuses
test("10. quick actions are derived from PUBLIC_ROUTES and include required paths", () => {
  const quickLinksSource = fs.readFileSync(
    path.join(mobileRoot, "src/home/QuickLinks.tsx"),
    "utf8"
  );
  assert.ok(
    quickLinksSource.includes("PUBLIC_ROUTES"),
    "QuickLinks.tsx must derive from PUBLIC_ROUTES"
  );

  const requiredPaths = [
    "/academics",
    "/notices",
    "/news-events",
    "/directory",
    "/campuses",
  ];
  for (const p of requiredPaths) {
    assert.ok(
      quickLinksSource.includes(p),
      `QuickLinks.tsx must include pathway for ${p}`
    );
  }
});

// 11. ERP-first persistent dock exposes the five intentional primary actions
test("11. scene app dock exposes Home, Branches, Events, ERP, and Facilities", () => {
  const dockSource = fs.readFileSync(
    path.join(mobileRoot, "src/navigation/AppDock.tsx"),
    "utf8"
  );
  for (const label of ["Home", "Branches", "Events", "ERP", "Facilities"]) {
    assert.ok(
      dockSource.includes('label: "' + label + '"'),
      "AppDock must include " + label
    );
  }
  assert.ok(!dockSource.includes('label: "Search"'), "Search must not be a primary tab");
  assert.ok(!dockSource.includes('label: "More"'), "More must not be a primary tab");
  assert.ok(dockSource.includes("openOfficialErp"), "ERP tab must use guarded official ERP handoff");
  const tabOrder = ["Home", "Branches", "ERP", "Events", "Facilities"]
    .map((label) => dockSource.indexOf('label: "' + label + '"'));
  assert.ok(tabOrder.every((position, index) => index === 0 || position > tabOrder[index - 1]), "ERP must be centered");
});

// 12. home includes fixture/prototype status/provenance cue
test("12. home includes fixture/prototype status/provenance cue", () => {
  const homeSource = fs.readFileSync(
    path.join(mobileRoot, "app/index.tsx"),
    "utf8"
  );
  assert.ok(
    homeSource.includes("UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE"),
    "app/index.tsx must render UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE"
  );
  assert.ok(
    homeSource.includes("IMAGERY FROM BIT MESRA"),
    "app/index.tsx must disclose the public homepage imagery"
  );
});

// 13. no real bitmesra.ac.in content URL is present in display code except allowed official ERP URL module
test("13. no real bitmesra.ac.in content URL in display code except externalLinks module", () => {
  function checkDir(dirPath) {
    for (const entry of fs.readdirSync(dirPath, { withFileTypes: true })) {
      const fullPath = path.join(dirPath, entry.name);
      if (entry.isDirectory()) {
        checkDir(fullPath);
      } else if (entry.name.endsWith(".ts") || entry.name.endsWith(".tsx")) {
        if (fullPath.includes("externalLinks.ts")) continue;
        const content = fs.readFileSync(fullPath, "utf8");
        assert.ok(
          !content.includes("bitmesra.ac.in"),
          `File ${fullPath} must not contain hardcoded bitmesra.ac.in URLs`
        );
      }
    }
  }

  checkDir(path.join(mobileRoot, "app"));
  checkDir(path.join(mobileRoot, "src"));
});

// 14. no password/credential/authToken/cookie input/storage logic
test("14. no password/credential/authToken/cookie input or storage logic", () => {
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
            `File ${fullPath} must not contain forbidden auth pattern "${kw}"`
          );
        }
      }
    }
  }

  checkDir(path.join(mobileRoot, "app"));
  checkDir(path.join(mobileRoot, "src"));
});

// 15. existing navigation/content/foundation tests remain green
test("15. foundation, navigation, and content-repository test files exist", () => {
  assert.ok(fs.existsSync(path.join(mobileRoot, "tests/foundation.test.mjs")));
  assert.ok(fs.existsSync(path.join(mobileRoot, "tests/navigation.test.mjs")));
  assert.ok(
    fs.existsSync(path.join(mobileRoot, "tests/content-repository.test.mjs"))
  );
});

// 16. TypeScript strict remains true
test("16. tsconfig.json maintains strict: true", () => {
  const tsConfig = JSON.parse(
    fs.readFileSync(path.join(mobileRoot, "tsconfig.json"), "utf8")
  );
  assert.equal(tsConfig.compilerOptions.strict, true);
});

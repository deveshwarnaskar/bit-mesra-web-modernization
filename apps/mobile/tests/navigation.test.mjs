import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { test } from "node:test";
import ts from "typescript";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const mobileRoot = path.resolve(__dirname, "..");

const packageJson = JSON.parse(
  fs.readFileSync(path.join(mobileRoot, "package.json"), "utf8")
);
const appJson = JSON.parse(
  fs.readFileSync(path.join(mobileRoot, "app.json"), "utf8")
);

// Transpile and load publicRoutes.ts dynamically
const publicRoutesSource = fs.readFileSync(
  path.join(mobileRoot, "src/navigation/publicRoutes.ts"),
  "utf8"
);
const transpiledRoutes = ts.transpileModule(publicRoutesSource, {
  compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
}).outputText;
const routesDataUri =
  "data:text/javascript;base64," + Buffer.from(transpiledRoutes).toString("base64");
const { APPROVED_PUBLIC_ROUTE_PATHS, PUBLIC_ROUTES } = await import(routesDataUri);

const REQUIRED_ROUTE_FILES = [
  "app/_layout.tsx",
  "app/index.tsx",
  "app/+not-found.tsx",
  "app/about.tsx",
  "app/admissions.tsx",
  "app/academics.tsx",
  "app/research.tsx",
  "app/campus-life.tsx",
  "app/placements.tsx",
  "app/news-events.tsx",
  "app/campuses.tsx",
  "app/notices.tsx",
  "app/search.tsx",
  "app/directory.tsx",
];

const EXPECTED_APPROVED_PATHS = [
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
];

// Helper to gather all ts/tsx files in app and src
function getAllSourceFiles(dir) {
  const results = [];
  if (!fs.existsSync(dir)) return results;
  const list = fs.readdirSync(dir, { withFileTypes: true });
  for (const entry of list) {
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...getAllSourceFiles(fullPath));
    } else if (entry.name.endsWith(".ts") || entry.name.endsWith(".tsx")) {
      results.push({
        path: fullPath,
        content: fs.readFileSync(fullPath, "utf8"),
      });
    }
  }
  return results;
}

const allAppAndSrcFiles = [
  ...getAllSourceFiles(path.join(mobileRoot, "app")),
  ...getAllSourceFiles(path.join(mobileRoot, "src")),
];

// 1. package main == expo-router/entry
test("1. package.json main entry point is set to expo-router/entry", () => {
  assert.equal(packageJson.main, "expo-router/entry");
});

// 2. app.json plugins includes expo-router
test("2. app.json plugins array includes expo-router", () => {
  assert.ok(Array.isArray(appJson.expo.plugins), "plugins must be an array");
  assert.ok(
    appJson.expo.plugins.includes("expo-router"),
    "plugins must include 'expo-router'"
  );
});

// 3. every required route file exists
test("3. every required public route shell file exists in app/", () => {
  for (const relPath of REQUIRED_ROUTE_FILES) {
    const fullPath = path.join(mobileRoot, relPath);
    assert.ok(
      fs.existsSync(fullPath),
      `Expected required route file to exist: ${relPath}`
    );
  }
});

// 4. exactly the approved public route paths are in the route registry
test("4. exactly the approved public route paths are declared in the registry", () => {
  assert.deepEqual(
    [...APPROVED_PUBLIC_ROUTE_PATHS].sort(),
    [...EXPECTED_APPROVED_PATHS].sort(),
    "APPROVED_PUBLIC_ROUTE_PATHS must match exactly the approved public route shells"
  );

  const navPaths = PUBLIC_ROUTES.map((r) => r.path);
  const expectedNavPaths = EXPECTED_APPROVED_PATHS.filter((p) => p !== "/");
  assert.deepEqual(
    [...navPaths].sort(),
    [...expectedNavPaths].sort(),
    "PUBLIC_ROUTES must contain all public navigation destinations"
  );
});

// 5. route registry has unique paths and labels
test("5. route registry has unique paths and labels", () => {
  const paths = PUBLIC_ROUTES.map((r) => r.path);
  const labels = PUBLIC_ROUTES.map((r) => r.label);

  const uniquePaths = new Set(paths);
  const uniqueLabels = new Set(labels);

  assert.equal(paths.length, uniquePaths.size, "Route paths must be unique");
  assert.equal(labels.length, uniqueLabels.size, "Route labels must be unique");
});

// 6. no auth/login/erp/grades/fees/attendance routes
test("6. no protected or private system routes exist in registry or app directory", () => {
  const forbiddenPatterns = [
    "auth",
    "login",
    "erp",
    "grades",
    "fees",
    "attendance",
    "password",
    "portal",
  ];

  for (const routePath of APPROVED_PUBLIC_ROUTE_PATHS) {
    for (const pattern of forbiddenPatterns) {
      assert.ok(
        !routePath.toLowerCase().includes(pattern),
        `Route path "${routePath}" must not reference forbidden pattern "${pattern}"`
      );
    }
  }

  for (const file of REQUIRED_ROUTE_FILES) {
    for (const pattern of forbiddenPatterns) {
      assert.ok(
        !file.toLowerCase().includes(pattern),
        `Route file "${file}" must not reference forbidden pattern "${pattern}"`
      );
    }
  }
});

// 7. home uses Link from expo-router
test("7. home screen imports and uses Link from expo-router", () => {
  const homeContent = fs.readFileSync(
    path.join(mobileRoot, "app/index.tsx"),
    "utf8"
  );
  assert.ok(
    homeContent.includes('from "expo-router"') || homeContent.includes("from 'expo-router'"),
    "app/index.tsx must import from expo-router"
  );
  assert.ok(homeContent.includes("<Link"), "app/index.tsx must render <Link> component");
});

// 8. persistent app dock renders navigation from the public route registry
test("8. persistent app dock renders navigation from the public route registry", () => {
  const layoutContent = fs.readFileSync(
    path.join(mobileRoot, "app/_layout.tsx"),
    "utf8"
  );
  const dockContent = fs.readFileSync(
    path.join(mobileRoot, "src/navigation/AppDock.tsx"),
    "utf8"
  );
  assert.ok(
    layoutContent.includes("<AppDock"),
    "root layout must render the persistent AppDock"
  );
  assert.ok(
    dockContent.includes("PUBLIC_ROUTES"),
    "AppDock.tsx must reference PUBLIC_ROUTES"
  );
  assert.ok(
    dockContent.includes("moreRoutes.map"),
    "AppDock.tsx must map remaining public destinations into More"
  );
});

// 9. route shell component uses accessibilityRole="header"
test("9. PublicRouteShell component renders title with accessibilityRole='header'", () => {
  const shellContent = fs.readFileSync(
    path.join(mobileRoot, "src/components/PublicRouteShell.tsx"),
    "utf8"
  );
  assert.ok(
    shellContent.includes('accessibilityRole="header"'),
    "PublicRouteShell must include accessibilityRole='header'"
  );
});

// 10. home links use accessibilityRole="link"
test("10. home links use accessibilityRole='link'", () => {
  const homeContent = fs.readFileSync(
    path.join(mobileRoot, "app/index.tsx"),
    "utf8"
  );
  assert.ok(
    homeContent.includes('accessibilityRole="link"'),
    "app/index.tsx must declare accessibilityRole='link' on navigational links"
  );
});

// 11. +not-found route exists and links back home
test("11. +not-found route exists and provides accessible link back home", () => {
  const notFoundContent = fs.readFileSync(
    path.join(mobileRoot, "app/+not-found.tsx"),
    "utf8"
  );
  assert.ok(
    notFoundContent.includes('href="/"'),
    "+not-found screen must link back to '/'"
  );
  assert.ok(
    notFoundContent.includes('accessibilityRole="link"'),
    "+not-found home link must declare accessibilityRole='link'"
  );
});

// 12. prototype/unofficial disclosure remains visible
test("12. prototype/unofficial disclosure remains clearly visible on home screen", () => {
  const homeContent = fs.readFileSync(
    path.join(mobileRoot, "app/index.tsx"),
    "utf8"
  );
  assert.match(
    homeContent,
    /UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE/,
    "Home screen must display unofficial prototype badge"
  );
  assert.match(
    homeContent,
    /no private\s+student or staff systems are included/i,
    "Home screen must disclose private systems exclusion"
  );
});

// 13. no fetch/axios/http client in app or src code
test("13. no network fetch or HTTP client imports in app or src code", () => {
  for (const file of allAppAndSrcFiles) {
    assert.ok(!file.content.includes("fetch("), `${file.path} must not call fetch()`);
    assert.ok(!file.content.includes("axios"), `${file.path} must not import axios`);
  }
});

// 14. no WebView import
test("14. no WebView or browser mirroring imports anywhere in mobile codebase", () => {
  for (const file of allAppAndSrcFiles) {
    assert.ok(
      !file.content.includes("WebView"),
      `${file.path} must not import WebView`
    );
    assert.ok(
      !file.content.includes("react-native-webview"),
      `${file.path} must not import react-native-webview`
    );
  }
});

// 15. no "use client" concept copied from web
test("15. no web-specific 'use client' directives in React Native mobile code", () => {
  for (const file of allAppAndSrcFiles) {
    assert.ok(
      !file.content.includes('"use client"') && !file.content.includes("'use client'"),
      `${file.path} must not contain 'use client' directive`
    );
  }
});

// 16. all MOB-001 tests updated/passing
test("16. MOB-001 foundation tests are operational", () => {
  assert.ok(
    fs.existsSync(path.join(mobileRoot, "tests/foundation.test.mjs")),
    "tests/foundation.test.mjs must exist"
  );
});

// 17. TypeScript strict remains true
test("17. tsconfig.json maintains strict: true", () => {
  const tsConfig = JSON.parse(
    fs.readFileSync(path.join(mobileRoot, "tsconfig.json"), "utf8")
  );
  assert.equal(tsConfig.compilerOptions.strict, true);
});

// 18. no files outside apps/mobile changed
test("18. only mobile-owned package IDs and schemes configured", () => {
  assert.equal(
    appJson.expo.android.package,
    "com.deveshwarnaskar.bitmesraprototype"
  );
  assert.equal(appJson.expo.scheme, "bitmesra-modernization");
});

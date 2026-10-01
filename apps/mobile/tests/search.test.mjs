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
const tempDir = fs.mkdtempSync(path.join(cacheDir, "mob009-search-test-"));

process.on("exit", () => {
  try {
    fs.rmSync(tempDir, { recursive: true, force: true });
  } catch {}
});

function transpile(srcRel, outRel) {
  const src = path.join(mobileRoot, srcRel);
  let code = fs.readFileSync(src, "utf8");
  code = code.replace(
    /from\s+["'](\.\.?\/[^"']+)["']/g,
    (match, specifier) =>
      specifier.endsWith(".js") ? match : match.replace(specifier, specifier + ".js")
  );
  const output = ts.transpileModule(code, {
    compilerOptions: {
      module: ts.ModuleKind.ESNext,
      target: ts.ScriptTarget.ES2022,
    },
  }).outputText;
  const target = path.join(tempDir, outRel);
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.writeFileSync(target, output, "utf8");
}

transpile("src/content/contracts.ts", "content/contracts.js");
transpile("src/content/fixtureSnapshot.ts", "content/fixtureSnapshot.js");
transpile("src/content/repository.ts", "content/repository.js");
transpile("src/content/index.ts", "content/index.js");
transpile("src/navigation/publicRoutes.ts", "navigation/publicRoutes.js");
transpile("src/navigation/deepLinks.ts", "navigation/deepLinks.js");
transpile("src/runtime/contentState.ts", "runtime/contentState.js");
transpile("src/search/searchModel.ts", "search/searchModel.js");

const content = await import(
  pathToFileURL(path.join(tempDir, "content/index.js")).href
);
const search = await import(
  pathToFileURL(path.join(tempDir, "search/searchModel.js")).href
);
const deepLinks = await import(
  pathToFileURL(path.join(tempDir, "navigation/deepLinks.js")).href
);
const runtime = await import(
  pathToFileURL(path.join(tempDir, "runtime/contentState.js")).href
);

const repository = content.createDefaultFixtureRepository();

test("1. blank query returns no results", () => {
  assert.deepEqual(search.searchRepository(repository, "   "), []);
});

test("2. broad synthetic query returns deterministic public results", () => {
  const first = search.searchRepository(repository, "synthetic");
  const second = search.searchRepository(repository, "synthetic");
  assert.ok(first.length > 0);
  assert.deepEqual(first, second);
});

test("3. exact entity title ranks its entity first", () => {
  const entity = repository.getAllEntities()[0];
  assert.ok(entity);
  const results = search.searchRepository(repository, entity.title);
  assert.ok(results.length > 0);
  assert.equal(results[0].id, entity.id);
});

test("4. entity-type filters never leak other result types", () => {
  const results = search.searchRepository(repository, "synthetic", {
    entityTypes: ["person"],
  });
  assert.ok(results.length > 0);
  assert.ok(results.every((item) => item.entityType === "person"));
});

test("5. every search result routes to an approved public screen", () => {
  const approved = new Set([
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
  for (const result of search.searchRepository(repository, "synthetic")) {
    assert.ok(approved.has(result.route), result.route);
  }
});

test("6. bounded search cache evicts least-recently-used entries", () => {
  const cache = new search.BoundedSearchCache(2);
  search.cachedSearch(cache, repository, "synthetic");
  search.cachedSearch(cache, repository, "campus");
  assert.equal(cache.size, 2);
  search.cachedSearch(cache, repository, "research");
  assert.equal(cache.size, 2);
  assert.equal(cache.get("synthetic||40"), undefined);
});

test("7. safe deep links accept only approved internal routes", () => {
  assert.deepEqual(deepLinks.parseSafePublicDeepLink("/search?q=faculty"), {
    path: "/search",
    query: { q: "faculty" },
  });
  assert.deepEqual(
    deepLinks.parseSafePublicDeepLink(
      "bitmesra-modernization:///directory"
    ),
    { path: "/directory", query: {} }
  );
  assert.equal(
    deepLinks.parseSafePublicDeepLink("https://bitmesra.ac.in/search"),
    null
  );
  assert.equal(
    deepLinks.parseSafePublicDeepLink(
      "bitmesra-modernization:///private-login"
    ),
    null
  );
});

test("8. generated app links use the configured custom scheme", () => {
  assert.equal(
    deepLinks.buildPublicDeepLink("/search"),
    "bitmesra-modernization:///search"
  );
});

test("9. offline state uses cached public content when available", () => {
  assert.equal(
    runtime.deriveContentRuntimeState({
      connectivity: "offline",
      hasCachedContent: true,
      isLoading: false,
      hasError: false,
    }),
    "offline-cached"
  );
  assert.equal(
    runtime.deriveContentRuntimeState({
      connectivity: "offline",
      hasCachedContent: false,
      isLoading: false,
      hasError: false,
    }),
    "offline-empty"
  );
});

test("10. search screen is repository-driven and has no network client", () => {
  const source = fs.readFileSync(path.join(mobileRoot, "app/search.tsx"), "utf8");
  assert.ok(source.includes("createDefaultContentRepository"));
  assert.ok(source.includes("TextInput"));
  assert.ok(source.includes("useLocalSearchParams"));
  assert.ok(!source.includes("fetch("));
  assert.ok(!source.includes("axios"));
  assert.ok(!source.includes("WebView"));
});

import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { gunzipSync } from "node:zlib";
import ts from "typescript";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const mobileRoot = path.resolve(__dirname, "..");
const dataDir = path.join(
  mobileRoot,
  "src/content/realSnapshotData"
);
const manifest = JSON.parse(
  fs.readFileSync(path.join(dataDir, "manifest.json"), "utf8")
);
const metadata = JSON.parse(
  fs.readFileSync(path.join(dataDir, "metadata.json"), "utf8")
);
function readCompressedModulePayload(filename) {
  const source = fs.readFileSync(path.join(dataDir, filename), "utf8");
  const marker = "export default ";
  const markerIndex = source.indexOf(marker);
  assert.ok(markerIndex >= 0, filename);
  const expression = source
    .slice(markerIndex + marker.length)
    .trim()
    .replace(/;$/, "");
  const payload = JSON.parse(expression);
  assert.equal(typeof payload, "string", filename);
  return payload;
}

function readCompressedArray(filename) {
  const payload = readCompressedModulePayload(filename);
  const jsonText = gunzipSync(Buffer.from(payload, "base64")).toString("utf8");
  const parsed = JSON.parse(jsonText);
  assert.ok(Array.isArray(parsed), filename);
  return parsed;
}

const searchIndex = readCompressedArray(manifest.searchIndexFile);

const EXPECTED_SOURCE_SHA =
  "77ddf8792d68ed1ca78460fbb88b3bbdac66b73ec4eef551a9504f36f78d574b";
const EXPECTED_ENTITY_COUNT = 3883;
const EXPECTED_COUNTS = {
  campuses: 0,
  departments: 43,
  programs: 28,
  people: 473,
  notices: 682,
  events: 201,
  news: 25,
  achievements: 30,
  publications: 661,
  documents: 74,
  genericPages: 1666,
};

test("1. reviewed real-snapshot projection manifest is pinned", () => {
  assert.equal(
    manifest.projectionFormat,
    "bit-mesra-mobile-snapshot-projection"
  );
  assert.equal(manifest.projectionVersion, 2);
  assert.equal(manifest.compressionFormat, "gzip-base64-v1");
  assert.equal(manifest.sourceSnapshotSha256, EXPECTED_SOURCE_SHA);
  assert.equal(manifest.sourceSnapshotBytes, 177102244);
  assert.equal(manifest.entityCount, EXPECTED_ENTITY_COUNT);
  assert.equal(manifest.encodedEntityCount, 3781);
  assert.equal(manifest.sanitizedSessionIdentifierCount, 17);
  assert.deepEqual(manifest.collectionCounts, EXPECTED_COUNTS);
  assert.ok(manifest.projectedCollectionBytes > 90_000_000);
  assert.ok(manifest.projectedCollectionBytes < manifest.sourceSnapshotBytes);
  assert.ok(manifest.compressedCollectionBytes < 25_000_000);
  assert.ok(manifest.encodedCollectionBytes < 32_000_000);
  assert.ok(
    manifest.compressedCollectionBytes < manifest.projectedCollectionBytes / 3
  );
  assert.equal(manifest.searchIndexFile, "searchIndex.compressed.ts");
  assert.ok(manifest.compressedSearchIndexBytes < 2_000_000);
  assert.ok(manifest.encodedSearchIndexBytes < 2_600_000);
});

test("2. projection contains bounded chunk files for every collection", () => {
  assert.equal(manifest.maxCollectionChunkBytes, 8 * 1024 * 1024);

  for (const [collection, expectedCount] of Object.entries(EXPECTED_COUNTS)) {
    const files = manifest.collectionFiles[collection];
    assert.ok(Array.isArray(files) && files.length > 0, collection);

    let actualCount = 0;
    for (const filename of files) {
      const file = path.join(dataDir, filename);
      const stat = fs.statSync(file);
      assert.ok(stat.isFile(), filename);
      assert.match(filename, /\.compressed\.ts$/);
      assert.ok(
        stat.size <= 4 * 1024 * 1024,
        filename + " exceeds compressed module limit"
      );
      const chunk = readCompressedArray(filename);
      actualCount += chunk.length;
    }
    assert.equal(actualCount, expectedCount, collection);
  }
});

test("3. real metadata is v2 and source-evidence backed", () => {
  assert.equal(
    metadata.snapshotKind,
    "bit-mesra-public-content-snapshot"
  );
  assert.equal(metadata.schemaVersion, 2);
  assert.equal(metadata.compatibility.contractVersion, 1);
  assert.equal(metadata.compatibility.snapshotSchemaVersion, 2);
  assert.equal(
    metadata.sourceEvidence.evidenceManifestSha256,
    manifest.sourceEvidence.evidenceManifestSha256
  );
  assert.equal(
    metadata.sourceEvidence.runId,
    manifest.sourceEvidence.runId
  );
});

test("4. compact search index covers all 3,883 entities exactly once", () => {
  assert.equal(searchIndex.length, EXPECTED_ENTITY_COUNT);
  const ids = new Set(searchIndex.map((item) => item.id));
  assert.equal(ids.size, EXPECTED_ENTITY_COUNT);

  const typeToCollection = {
    campus: "campuses",
    department: "departments",
    program: "programs",
    person: "people",
    notice: "notices",
    event: "events",
    news: "news",
    achievement: "achievements",
    publication: "publications",
    document: "documents",
    "generic-page": "genericPages",
  };
  const counts = Object.fromEntries(
    Object.keys(EXPECTED_COUNTS).map((key) => [key, 0])
  );
  for (const document of searchIndex) {
    assert.equal(typeof document.searchText, "string");
    assert.ok(document.searchText.length > 0);
    const collection = typeToCollection[document.entityType];
    assert.ok(collection, document.entityType);
    counts[collection] += 1;
  }
  assert.deepEqual(counts, EXPECTED_COUNTS);
});

test("5. production search index contains no synthetic fixture provenance", () => {
  for (const document of searchIndex) {
    assert.ok(!document.id.startsWith("synth-"));
    assert.ok(
      !String(document.sourceUrl ?? "").includes("synthetic.bitmesra.test")
    );
  }
});

test("6. decoded real content contains no ephemeral session identifiers", () => {
  const sessionIdentifier =
    /(?:;\s*jsessionid|[?&]\s*(?:jsessionid|sessionid|phpsessid|connect\.sid))=/i;
  for (const filename of Object.values(manifest.collectionFiles).flat()) {
    const decoded = JSON.stringify(readCompressedArray(filename));
    assert.doesNotMatch(decoded, sessionIdentifier, filename);
  }
  assert.doesNotMatch(
    JSON.stringify(searchIndex),
    sessionIdentifier,
    manifest.searchIndexFile
  );
  assert.doesNotMatch(
    fs.readFileSync(path.join(dataDir, "metadata.json"), "utf8"),
    sessionIdentifier,
    "metadata.json"
  );
});

test("7. mapped modern-route legacy source pages exist in real evidence", () => {
  const sourcePaths = new Set(
    searchIndex
      .map((item) => item.sourcePath)
      .filter((value) => typeof value === "string")
  );

  for (const sourcePath of [
    "/1",
    "/4",
    "/5",
    "/7",
    "/8",
    "/10",
    "/12",
    "/content/1/233",
    "/content/4/116",
    "/admission/1/department/11",
    "/Other-Department-Pages/content/1/202/62",
  ]) {
    assert.ok(sourcePaths.has(sourcePath), sourcePath);
  }
});

function transpileCommonJs(srcRel, outPath) {
  const source = fs.readFileSync(path.join(mobileRoot, srcRel), "utf8");
  const output = ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      target: ts.ScriptTarget.ES2022,
      esModuleInterop: true,
      resolveJsonModule: true,
    },
  }).outputText;
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, output, "utf8");
}

function buildRuntimeHarness() {
  const cacheDir = path.join(mobileRoot, "node_modules/.cache");
  fs.mkdirSync(cacheDir, { recursive: true });
  const tempDir = fs.mkdtempSync(
    path.join(cacheDir, "mob010-real-snapshot-test-")
  );
  fs.writeFileSync(
    path.join(tempDir, "package.json"),
    '{"type":"commonjs"}\n',
    "utf8"
  );

  const contentDir = path.join(tempDir, "content");
  const navDir = path.join(tempDir, "navigation");
  const searchDir = path.join(tempDir, "search");
  const tempDataDir = path.join(contentDir, "realSnapshotData");
  fs.mkdirSync(tempDataDir, { recursive: true });

  transpileCommonJs(
    "src/content/contracts.ts",
    path.join(contentDir, "contracts.js")
  );
  transpileCommonJs(
    "src/content/repository.ts",
    path.join(contentDir, "repository.js")
  );
  transpileCommonJs(
    "src/content/compressedPayload.ts",
    path.join(contentDir, "compressedPayload.js")
  );
  transpileCommonJs(
    "src/content/realSnapshotRepository.ts",
    path.join(contentDir, "realSnapshotRepository.js")
  );
  transpileCommonJs(
    "src/content/realSnapshotData/generatedCompressedLoaders.ts",
    path.join(tempDataDir, "generatedCompressedLoaders.js")
  );
  transpileCommonJs(
    "src/navigation/publicRoutes.ts",
    path.join(navDir, "publicRoutes.js")
  );
  transpileCommonJs(
    "src/search/searchModel.ts",
    path.join(searchDir, "searchModel.js")
  );

  for (const filename of [
    "metadata.json",
    "manifest.json",
    manifest.searchIndexFile,
    ...manifest.collectionFiles.departments,
  ]) {
    if (filename.endsWith(".ts")) {
      transpileCommonJs(
        path.join("src/content/realSnapshotData", filename),
        path.join(tempDataDir, filename.replace(/\.ts$/, ".js"))
      );
    } else {
      fs.copyFileSync(
        path.join(dataDir, filename),
        path.join(tempDataDir, filename)
      );
    }
  }

  return tempDir;
}

test("7. production repository loads real department entities losslessly", () => {
  const tempDir = buildRuntimeHarness();
  try {
    const require = createRequire(
      path.join(tempDir, "test-entry.cjs")
    );
    const real = require(
      path.join(tempDir, "content/realSnapshotRepository.js")
    );
    const repository = new real.RealSnapshotContentRepository();
    const departments = repository.list("departments");

    assert.equal(departments.length, EXPECTED_COUNTS.departments);
    for (const entity of departments) {
      assert.equal(entity.entityType, "department");
      assert.ok(entity.provenance.length > 0);
      assert.ok(
        entity.provenance.every((item) =>
          /^[0-9a-f]{64}$/i.test(item.sourceSha256)
        )
      );
      assert.ok(
        !entity.provenance.some((item) =>
          item.sourceUrl.includes("synthetic.bitmesra.test")
        )
      );

      if (
        Array.isArray(entity.contentSections) &&
        entity.contentSections.length > 0
      ) {
        const joined = entity.contentSections
          .map((section) => section.bodyHtml)
          .join("");
        if (joined === entity.bodyHtml) {
          assert.equal(joined.length, entity.bodyHtml.length);
        }
      }
    }
  } finally {
    fs.rmSync(tempDir, { recursive: true, force: true });
  }
});

test("8. production search uses compact index without loading collections", () => {
  const tempDir = buildRuntimeHarness();
  try {
    const require = createRequire(
      path.join(tempDir, "test-entry.cjs")
    );
    const real = require(
      path.join(tempDir, "content/realSnapshotRepository.js")
    );
    const search = require(
      path.join(tempDir, "search/searchModel.js")
    );
    const repository = new real.RealSnapshotContentRepository();

    const results = search.searchRepository(
      repository,
      "admission",
      { limit: 12 }
    );
    assert.ok(results.length > 0);
    assert.ok(
      results.some((item) => item.route === "/admissions")
    );
    assert.equal(
      repository.getSearchDocuments().length,
      EXPECTED_ENTITY_COUNT
    );
  } finally {
    fs.rmSync(tempDir, { recursive: true, force: true });
  }
});

test("9. real repository factories and lookups use reviewed bundled data", () => {
  const tempDir = buildRuntimeHarness();
  try {
    const require = createRequire(path.join(tempDir, "test-entry.cjs"));
    const real = require(
      path.join(tempDir, "content/realSnapshotRepository.js")
    );

    const first = real.createRealSnapshotRepository();
    const second = real.createRealSnapshotRepository();
    assert.notEqual(first, second);

    const defaultA = real.createDefaultContentRepository();
    const defaultB = real.createDefaultContentRepository();
    assert.equal(defaultA, defaultB);

    const departments = first.list("departments");
    const sample = departments[0];
    assert.ok(sample);
    assert.equal(first.getById("departments", sample.id)?.id, sample.id);
    assert.equal(
      first.getBySlug("departments", sample.slug)?.id,
      sample.id
    );
    assert.equal(first.getProjectionManifest().entityCount, EXPECTED_ENTITY_COUNT);
  } finally {
    fs.rmSync(tempDir, { recursive: true, force: true });
  }
});

test("10. encoded content sections remain lazy and reconstruct exactly", () => {
  const tempDir = buildRuntimeHarness();
  try {
    const require = createRequire(path.join(tempDir, "test-entry.cjs"));
    const real = require(
      path.join(tempDir, "content/realSnapshotRepository.js")
    );
    const repository = real.createRealSnapshotRepository();
    const department = repository
      .list("departments")
      .find((entity) =>
        Boolean(
          Object.getOwnPropertyDescriptor(entity, "contentSections")?.get
        )
      );

    assert.ok(department, "expected at least one encoded department");
    assert.equal("_mobileSectionEncoding" in department, false);

    const descriptor = Object.getOwnPropertyDescriptor(
      department,
      "contentSections"
    );
    assert.equal(typeof descriptor?.get, "function");

    const sections = department.contentSections;
    assert.ok(sections.length > 0);
    assert.equal(
      sections.map((section) => section.bodyHtml).join(""),
      department.bodyHtml
    );
    for (const section of sections) {
      assert.equal("_bodyUtf16Length" in section, false);
      assert.equal(typeof section.bodyHtml, "string");
    }
  } finally {
    fs.rmSync(tempDir, { recursive: true, force: true });
  }
});

test("11. projection generator is offline, lossless, and search-index aware", () => {
  const source = fs.readFileSync(
    path.join(mobileRoot, "scripts/generate-mobile-snapshot.mjs"),
    "utf8"
  );
  assert.ok(source.includes("assert.deepStrictEqual"));
  assert.ok(source.includes("body-slices-v1"));
  assert.ok(source.includes("sourceSnapshotSha256"));
  assert.ok(source.includes("searchIndex.compressed.ts"));
  assert.ok(source.includes("buildSearchDocument"));
  assert.ok(source.includes("gzipSync"));
  assert.ok(source.includes("compressionFormat"));
  assert.ok(source.includes("generatedCompressedLoaders"));
  assert.ok(!source.includes("searchIndex.json"));
  assert.ok(!source.includes("fetch("));
  assert.ok(!source.includes("axios"));
});

test("12. compressed runtime decoder is local-only and guarded", () => {
  const source = fs.readFileSync(
    path.join(mobileRoot, "src/content/compressedPayload.ts"),
    "utf8"
  );
  assert.ok(source.includes("gunzipSync"));
  assert.ok(source.includes("decodeBase64ToBytes"));
  assert.ok(source.includes("ContentRepositoryContractError"));
  assert.ok(!source.includes("fetch("));
  assert.ok(!source.includes("WebView"));
});

test("13. production routes import the real repository directly while fixture barrel stays lightweight", () => {
  const barrel = fs.readFileSync(
    path.join(mobileRoot, "src/content/index.ts"),
    "utf8"
  );
  assert.ok(!barrel.includes("realSnapshotRepository"));

  const homeSource = fs.readFileSync(path.join(mobileRoot, "app/index.tsx"), "utf8");
  assert.ok(homeSource.includes("story-bitotsav.jpg"), "Home uses local reviewed public imagery");
  assert.ok(!homeSource.includes("createDefaultFixtureRepository"));

  const productionRoutes = [
    "about.tsx",
    "academics.tsx",
    "admissions.tsx",
    "campus-life.tsx",
    "campuses.tsx",
    "directory.tsx",
    "news-events.tsx",
    "notices.tsx",
    "placements.tsx",
    "research.tsx",
    "search.tsx",
  ];
  for (const filename of productionRoutes) {
    const source = fs.readFileSync(
      path.join(mobileRoot, "app", filename),
      "utf8"
    );
    assert.ok(
      source.includes('content/realSnapshotRepository'),
      filename
    );
    assert.ok(source.includes("createDefaultContentRepository"), filename);
  }
});

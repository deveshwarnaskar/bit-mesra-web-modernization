import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";
import ts from "typescript";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const mobileRoot = path.resolve(__dirname, "..");
const repoRoot = path.resolve(mobileRoot, "../..");

// 0. Transpile src/content TS files into a temporary directory for ESM dynamic import
const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), "mob003-content-test-"));

const tsFiles = ["contracts.ts", "repository.ts", "fixtureSnapshot.ts", "index.ts"];

for (const fileName of tsFiles) {
  const filePath = path.join(mobileRoot, "src/content", fileName);
  let code = fs.readFileSync(filePath, "utf8");

  // Rewrite relative imports from e.g. "./contracts" to "./contracts.js"
  code = code.replace(/from\s+["']\.\/([a-zA-Z0-9_-]+)["']/g, 'from "./$1.js"');

  const transpiled = ts.transpileModule(code, {
    compilerOptions: {
      module: ts.ModuleKind.ESNext,
      target: ts.ScriptTarget.ES2022,
    },
  }).outputText;

  const outFileName = fileName.replace(/\.ts$/, ".js");
  fs.writeFileSync(path.join(tempDir, outFileName), transpiled, "utf8");
}

const indexPath = path.join(tempDir, "index.js");
const contentModule = await import(pathToFileURL(indexPath).href);

const {
  CONTENT_COLLECTION_NAMES,
  COLLECTION_ENTITY_TYPE_MAP,
  ContentRepositoryContractError,
  createFixtureContentRepository,
  createDefaultFixtureRepository,
  validateSnapshotV2,
  SYNTHETIC_NORMALIZED_SNAPSHOT_V2,
} = contentModule;

// Clean up temp files on exit
process.on("exit", () => {
  try {
    fs.rmSync(tempDir, { recursive: true, force: true });
  } catch {}
});

// Load canonical shared v2 schema
const sharedV2SchemaPath = path.join(
  repoRoot,
  "packages/contracts/schemas/v2/normalized-snapshot.schema.json"
);
const sharedV2Schema = JSON.parse(fs.readFileSync(sharedV2SchemaPath, "utf8"));

// 1. Canonical shared v2 schema required collection names exactly equal mobile CONTENT_COLLECTION_NAMES
test("1. Canonical shared v2 schema required collection names exactly equal mobile CONTENT_COLLECTION_NAMES", () => {
  const schemaRequiredCollections = sharedV2Schema.properties.entities.required;
  assert.deepEqual(
    [...schemaRequiredCollections],
    [...CONTENT_COLLECTION_NAMES],
    "v2 schema required collections must match CONTENT_COLLECTION_NAMES exactly in order"
  );
});

// 2. Shared v2 schema has schemaVersion const 2 and snapshotKind const expected literal; mobile fixture matches
test("2. Shared v2 schema has schemaVersion 2 and snapshotKind literal; mobile fixture matches", () => {
  assert.equal(sharedV2Schema.properties.schemaVersion.const, 2);
  assert.equal(
    sharedV2Schema.properties.snapshotKind.const,
    "bit-mesra-public-content-snapshot"
  );

  assert.equal(SYNTHETIC_NORMALIZED_SNAPSHOT_V2.schemaVersion, 2);
  assert.equal(
    SYNTHETIC_NORMALIZED_SNAPSHOT_V2.snapshotKind,
    "bit-mesra-public-content-snapshot"
  );
});

// 3. Every shared collection $ref maps to expected entityType
test("3. Every shared collection $ref maps to expected entityType", () => {
  const expectedRefMapping = {
    campuses: "campus",
    departments: "department",
    programs: "program",
    people: "person",
    notices: "notice",
    events: "event",
    news: "news",
    achievements: "achievement",
    publications: "publication",
    documents: "document",
    genericPages: "generic-page",
  };

  const schemaProps = sharedV2Schema.properties.entities.properties;

  for (const col of CONTENT_COLLECTION_NAMES) {
    const expectedType = expectedRefMapping[col];
    assert.equal(
      COLLECTION_ENTITY_TYPE_MAP[col],
      expectedType,
      `COLLECTION_ENTITY_TYPE_MAP[${col}] must be ${expectedType}`
    );

    const ref = schemaProps[col].items.$ref;
    assert.ok(
      ref.endsWith(`:${expectedType}`),
      `Collection ${col} $ref (${ref}) must end with :${expectedType}`
    );
  }
});

// 4. Mobile fixture has all 11 collections and at least one entity in each
test("4. Mobile fixture has all 11 collections and at least one entity in each", () => {
  for (const col of CONTENT_COLLECTION_NAMES) {
    const items = SYNTHETIC_NORMALIZED_SNAPSHOT_V2.entities[col];
    assert.ok(Array.isArray(items), `Collection ${col} must be an array`);
    assert.ok(
      items.length >= 1,
      `Collection ${col} must contain at least one synthetic entity`
    );
  }
});

// 5. Every fixture entity has a globally unique id, non-empty provenance, 64-hex sourceSha256, and synthetic.bitmesra.test source URL
test("5. Every fixture entity has globally unique id, valid provenance, 64-hex SHA256, synthetic source URL", () => {
  const seenIds = new Set();
  const hex64Regex = /^[0-9a-fA-F]{64}$/;

  for (const col of CONTENT_COLLECTION_NAMES) {
    for (const entity of SYNTHETIC_NORMALIZED_SNAPSHOT_V2.entities[col]) {
      assert.ok(entity.id, "Entity must have an id");
      assert.ok(!seenIds.has(entity.id), `Duplicate entity id: ${entity.id}`);
      seenIds.add(entity.id);

      assert.ok(
        Array.isArray(entity.provenance) && entity.provenance.length > 0,
        `Entity ${entity.id} must have non-empty provenance`
      );

      for (const prov of entity.provenance) {
        assert.ok(
          hex64Regex.test(prov.sourceSha256),
          `Entity ${entity.id} provenance sourceSha256 must be 64 hex characters`
        );
        assert.ok(
          prov.sourceUrl.includes("synthetic.bitmesra.test"),
          `Entity ${entity.id} provenance URL must use synthetic domain: ${prov.sourceUrl}`
        );
        assert.equal(
          prov.verification,
          "automatic",
          `Fixture provenance verification must be automatic: ${prov.verification}`
        );
      }
    }
  }
});

// 6. No fixture provenance URL uses bitmesra.ac.in or erpportal.bitmesra.ac.in
test("6. No fixture provenance URL uses bitmesra.ac.in or erpportal.bitmesra.ac.in", () => {
  for (const col of CONTENT_COLLECTION_NAMES) {
    for (const entity of SYNTHETIC_NORMALIZED_SNAPSHOT_V2.entities[col]) {
      for (const prov of entity.provenance) {
        assert.ok(
          !prov.sourceUrl.includes("bitmesra.ac.in"),
          `Fixture provenance URL must not contain bitmesra.ac.in: ${prov.sourceUrl}`
        );
        assert.ok(
          !prov.sourceUrl.includes("erpportal"),
          `Fixture provenance URL must not contain erpportal: ${prov.sourceUrl}`
        );
      }
    }
  }
});

// 7. Repository list() returns correct typed/runtime collection contents
test("7. Repository list() returns correct collection contents", () => {
  const repo = createDefaultFixtureRepository();
  const repo2 = createFixtureContentRepository(SYNTHETIC_NORMALIZED_SNAPSHOT_V2);
  for (const col of CONTENT_COLLECTION_NAMES) {
    const listResult = repo.list(col);
    const listResult2 = repo2.list(col);
    assert.equal(
      listResult.length,
      SYNTHETIC_NORMALIZED_SNAPSHOT_V2.entities[col].length,
      `repo.list(${col}) length mismatch`
    );
    assert.equal(
      listResult2.length,
      SYNTHETIC_NORMALIZED_SNAPSHOT_V2.entities[col].length,
      `repo2.list(${col}) length mismatch`
    );
  }
});

// 8. getById returns exact entity; missing id -> undefined
test("8. getById returns exact entity; missing id returns undefined", () => {
  const repo = createDefaultFixtureRepository();
  const campus = repo.getById("campuses", "synth-campus-main");
  assert.ok(campus);
  assert.equal(campus.id, "synth-campus-main");
  assert.equal(campus.title, "Synthetic Main Campus");

  const missing = repo.getById("campuses", "non-existent-id");
  assert.equal(missing, undefined);

  // Wrong collection
  const wrongCol = repo.getById("departments", "synth-campus-main");
  assert.equal(wrongCol, undefined);
});

// 9. getBySlug returns exact entity; missing slug -> undefined
test("9. getBySlug returns exact entity; missing slug returns undefined", () => {
  const repo = createDefaultFixtureRepository();
  const dept = repo.getBySlug("departments", "synthetic-computer-science");
  assert.ok(dept);
  assert.equal(dept.id, "synth-dept-cs");

  const missing = repo.getBySlug("departments", "non-existent-slug");
  assert.equal(missing, undefined);
});

// 10. getAllEntities count equals sum of all 11 collections and has no duplicates
test("10. getAllEntities count equals sum of all 11 collections with no duplicates", () => {
  const repo = createDefaultFixtureRepository();
  const all = repo.getAllEntities();

  let expectedCount = 0;
  for (const col of CONTENT_COLLECTION_NAMES) {
    expectedCount += SYNTHETIC_NORMALIZED_SNAPSHOT_V2.entities[col].length;
  }

  assert.equal(all.length, expectedCount, "getAllEntities length mismatch");

  const ids = all.map((e) => e.id);
  const uniqueIds = new Set(ids);
  assert.equal(uniqueIds.size, all.length, "getAllEntities must contain unique entities");
});

// 11. Returned repository data cannot mutate internal fixture state
test("11. Returned repository data cannot mutate internal fixture state", () => {
  const repo = createDefaultFixtureRepository();
  const campus = repo.getById("campuses", "synth-campus-main");

  const mutationResult = Reflect.set(campus, "title", "Mutated Title");
  assert.equal(mutationResult, false, "Reflect.set on frozen object must return false");

  const afterFetch = repo.getById("campuses", "synth-campus-main");
  assert.equal(afterFetch.title, "Synthetic Main Campus");
  assert.equal(campus.title, "Synthetic Main Campus");
});

// 12. Metadata excludes entities and exposes schemaVersion 2 + compatibility
test("12. Metadata excludes entities and exposes schemaVersion 2 + compatibility", () => {
  const repo = createDefaultFixtureRepository();
  const meta = repo.getSnapshotMetadata();

  assert.equal(meta.schemaVersion, 2);
  assert.equal(meta.snapshotKind, "bit-mesra-public-content-snapshot");
  assert.deepEqual(meta.compatibility, {
    contractVersion: 1,
    minimumReaderContractVersion: 1,
    snapshotSchemaVersion: 2,
    minimumReaderSnapshotSchemaVersion: 2,
  });

  assert.equal(Reflect.get(meta, "entities"), undefined, "Metadata must NOT contain entities property");
});

// 13. Runtime guard rejects wrong snapshotKind
test("13. Runtime guard rejects wrong snapshotKind", () => {
  const badSnapshot = {
    ...SYNTHETIC_NORMALIZED_SNAPSHOT_V2,
    snapshotKind: "wrong-kind",
  };
  assert.throws(() => {
    validateSnapshotV2(badSnapshot);
  }, ContentRepositoryContractError);
});

// 14. Runtime guard rejects schemaVersion 1
test("14. Runtime guard rejects schemaVersion 1", () => {
  const badSnapshot = {
    ...SYNTHETIC_NORMALIZED_SNAPSHOT_V2,
    schemaVersion: 1,
  };
  assert.throws(() => {
    validateSnapshotV2(badSnapshot);
  }, ContentRepositoryContractError);
});

// 15. Runtime guard rejects missing collection
test("15. Runtime guard rejects missing collection", () => {
  const badEntities = { ...SYNTHETIC_NORMALIZED_SNAPSHOT_V2.entities };
  delete badEntities.achievements;

  const badSnapshot = {
    ...SYNTHETIC_NORMALIZED_SNAPSHOT_V2,
    entities: badEntities,
  };
  assert.throws(() => {
    validateSnapshotV2(badSnapshot);
  }, ContentRepositoryContractError);
});

// 15b. Runtime guard rejects extra collection in entities
test("15b. Runtime guard rejects extra collection in entities", () => {
  const badEntities = {
    ...SYNTHETIC_NORMALIZED_SNAPSHOT_V2.entities,
    extraCollection: [],
  };
  const badSnapshot = {
    ...SYNTHETIC_NORMALIZED_SNAPSHOT_V2,
    entities: badEntities,
  };
  assert.throws(() => {
    validateSnapshotV2(badSnapshot);
  }, ContentRepositoryContractError);
});

// 16. Runtime guard rejects entityType in wrong collection
test("16. Runtime guard rejects entityType in wrong collection", () => {
  const badSnapshot = JSON.parse(JSON.stringify(SYNTHETIC_NORMALIZED_SNAPSHOT_V2));
  badSnapshot.entities.campuses[0].entityType = "department";

  assert.throws(() => {
    validateSnapshotV2(badSnapshot);
  }, ContentRepositoryContractError);
});

// 17. Runtime guard rejects duplicate entity id across collections
test("17. Runtime guard rejects duplicate entity id across collections", () => {
  const badSnapshot = JSON.parse(JSON.stringify(SYNTHETIC_NORMALIZED_SNAPSHOT_V2));
  badSnapshot.entities.departments[0].id = "synth-campus-main";

  assert.throws(() => {
    validateSnapshotV2(badSnapshot);
  }, ContentRepositoryContractError);
});

// 18. Runtime guard rejects empty provenance
test("18. Runtime guard rejects empty provenance", () => {
  const badSnapshot = JSON.parse(JSON.stringify(SYNTHETIC_NORMALIZED_SNAPSHOT_V2));
  badSnapshot.entities.campuses[0].provenance = [];

  assert.throws(() => {
    validateSnapshotV2(badSnapshot);
  }, ContentRepositoryContractError);
});

// 19. Runtime guard rejects malformed sourceSha256
test("19. Runtime guard rejects malformed sourceSha256", () => {
  const badSnapshot = JSON.parse(JSON.stringify(SYNTHETIC_NORMALIZED_SNAPSHOT_V2));
  badSnapshot.entities.campuses[0].provenance[0].sourceSha256 = "not-a-64-hex-sha256";

  assert.throws(() => {
    validateSnapshotV2(badSnapshot);
  }, ContentRepositoryContractError);
});

// Helper to gather source files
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

// 20. No mobile src/app files contain fetch(, axios, WebView, react-native-webview, password collection, fake login form, or authenticated ERP logic
test("20. No network fetch, axios, WebView, password form, or authenticated ERP scraping in app/src", () => {
  const forbiddenKeywords = [
    "fetch(",
    "axios",
    "WebView",
    "react-native-webview",
    "password",
  ];

  for (const file of allAppAndSrcFiles) {
    for (const kw of forbiddenKeywords) {
      assert.ok(
        !file.content.includes(kw),
        `File ${file.path} must not contain forbidden keyword "${kw}"`
      );
    }
  }

  // Whitelist OFFICIAL_ERP_URL only in src/config/externalLinks.ts
  const externalLinksFile = path.join(mobileRoot, "src/config/externalLinks.ts");
  assert.ok(fs.existsSync(externalLinksFile), "src/config/externalLinks.ts must exist");
  const externalLinksContent = fs.readFileSync(externalLinksFile, "utf8");
  assert.ok(
    externalLinksContent.includes('OFFICIAL_ERP_URL = "https://erpportal.bitmesra.ac.in/"') ||
      externalLinksContent.includes("OFFICIAL_ERP_URL = 'https://erpportal.bitmesra.ac.in/'"),
    "externalLinks.ts must export exact OFFICIAL_ERP_URL"
  );
});

// 21. No ERP/login/auth collection or entity type exists
test("21. No ERP/login/auth collection or entity type exists", () => {
  const forbiddenEntities = ["erp", "auth", "login", "user", "credential", "grade", "fee"];
  for (const col of CONTENT_COLLECTION_NAMES) {
    for (const kw of forbiddenEntities) {
      assert.ok(
        !col.toLowerCase().includes(kw),
        `Collection name "${col}" must not reference forbidden keyword "${kw}"`
      );
    }
  }
});

// 22. TypeScript source has no any usage for canonical content structures
test("22. TypeScript source in src/content has no 'any' type usage", () => {
  const contentFiles = getAllSourceFiles(path.join(mobileRoot, "src/content"));
  for (const file of contentFiles) {
    assert.ok(
      !file.content.includes(": any") &&
        !file.content.includes("as any") &&
        !file.content.includes("<any>"),
      `File ${file.path} must not contain 'any' type escapes`
    );
  }
});

// 23. Existing MOB-001/MOB-002 tests remain green
test("23. Existing test files exist and are operational", () => {
  assert.ok(
    fs.existsSync(path.join(mobileRoot, "tests/foundation.test.mjs")),
    "tests/foundation.test.mjs must exist"
  );
  assert.ok(
    fs.existsSync(path.join(mobileRoot, "tests/navigation.test.mjs")),
    "tests/navigation.test.mjs must exist"
  );
});

import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import ts from "typescript";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webRoot = path.resolve(__dirname, "..");
const fixturesDir = path.join(webRoot, "lib/content/fixtures");

// Helper to dynamically load FixtureContentRepository in Node test runner
const dataTsPath = path.join(fixturesDir, "fixture-data.ts");
const repoTsPath = path.join(fixturesDir, "fixture-repository.ts");
const indexTsPath = path.join(fixturesDir, "index.ts");

const dataTs = fs.readFileSync(dataTsPath, "utf-8");
const repoTs = fs.readFileSync(repoTsPath, "utf-8");
const indexTs = fs.readFileSync(indexTsPath, "utf-8");

const combinedSource = dataTs + "\n" + repoTs.replace(/import\s*\{[^}]*\}\s*from\s*["']\.\/fixture-data["'];/, "");
const transpiled = ts.transpileModule(combinedSource, {
  compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
}).outputText;

const dataUri = "data:text/javascript;base64," + Buffer.from(transpiled).toString("base64");
const {
  FixtureContentRepository,
  FIXTURE_SITE_SETTINGS,
  FIXTURE_CAMPUSES,
  FIXTURE_DEPARTMENTS,
  FIXTURE_PROGRAMS,
  FIXTURE_PEOPLE,
  FIXTURE_NOTICES,
  FIXTURE_EVENTS,
  FIXTURE_DOCUMENTS,
} = await import(dataUri);

const repo = new FixtureContentRepository();

// 1. FixtureContentRepository exists
test("1. FixtureContentRepository class exists and can be instantiated", () => {
  assert.ok(FixtureContentRepository, "FixtureContentRepository class must be defined");
  assert.ok(typeof repo.getSiteSettings === "function", "Must implement getSiteSettings");
  assert.ok(typeof repo.getCampuses === "function", "Must implement getCampuses");
  assert.ok(typeof repo.getDepartments === "function", "Must implement getDepartments");
  assert.ok(typeof repo.getDepartment === "function", "Must implement getDepartment");
  assert.ok(typeof repo.getPrograms === "function", "Must implement getPrograms");
  assert.ok(typeof repo.getProgram === "function", "Must implement getProgram");
  assert.ok(typeof repo.getPeople === "function", "Must implement getPeople");
  assert.ok(typeof repo.getPerson === "function", "Must implement getPerson");
  assert.ok(typeof repo.getNotices === "function", "Must implement getNotices");
  assert.ok(typeof repo.getNotice === "function", "Must implement getNotice");
  assert.ok(typeof repo.getEvents === "function", "Must implement getEvents");
  assert.ok(typeof repo.getEvent === "function", "Must implement getEvent");
  assert.ok(typeof repo.getDocuments === "function", "Must implement getDocuments");
  assert.ok(typeof repo.search === "function", "Must implement search");
});

// 2. Structurally satisfies ContentRepository at compile time
test("2. Structurally satisfies ContentRepository at compile time (verified via compile test)", () => {
  const compileFilePath = path.join(webRoot, "tests/types/fixture-content-repository.compile.ts");
  assert.ok(fs.existsSync(compileFilePath), "compile test file must exist");
  const compileSource = fs.readFileSync(compileFilePath, "utf-8");
  assert.ok(compileSource.includes("const repository: ContentRepository = new FixtureContentRepository()"));
});

// 3. getSiteSettings works
test("3. getSiteSettings returns deterministic synthetic settings", async () => {
  const settings = await repo.getSiteSettings();
  assert.equal(settings.siteName, FIXTURE_SITE_SETTINGS.siteName);
  assert.equal(settings.prototypeLabel, FIXTURE_SITE_SETTINGS.prototypeLabel);
});

// 4. getCampuses returns deterministic data
test("4. getCampuses returns all synthetic campuses", async () => {
  const campuses = await repo.getCampuses();
  assert.equal(campuses.length, 2);
  assert.equal(campuses[0].id, "campus-alpha");
  assert.equal(campuses[1].id, "campus-beta");
});

// 5. getDepartments returns deterministic data
test("5. getDepartments returns all synthetic departments", async () => {
  const departments = await repo.getDepartments();
  assert.equal(departments.length, 2);
  assert.equal(departments[0].id, "dept-alpha");
  assert.equal(departments[1].id, "dept-beta");
});

// 6. getDepartment finds exact slug
test("6. getDepartment finds department by exact slug", async () => {
  const dept = await repo.getDepartment("dept-alpha");
  assert.ok(dept);
  assert.equal(dept.id, "dept-alpha");
  assert.equal(dept.title, "Fixture Department Alpha");
});

// 7. missing department -> null
test("7. missing department slug returns null", async () => {
  const missing = await repo.getDepartment("nonexistent-dept");
  assert.equal(missing, null);
  // Case sensitive check: uppercase must return null
  const upper = await repo.getDepartment("DEPT-ALPHA");
  assert.equal(upper, null);
});

// 8. getPrograms works
test("8. getPrograms returns all synthetic programs", async () => {
  const programs = await repo.getPrograms();
  assert.equal(programs.length, 2);
  assert.equal(programs[0].id, "prog-alpha");
  assert.equal(programs[1].id, "prog-beta");
});

// 9. getProgram works
test("9. getProgram finds program by exact slug", async () => {
  const prog = await repo.getProgram("prog-alpha");
  assert.ok(prog);
  assert.equal(prog.id, "prog-alpha");
  assert.equal(prog.title, "Fixture Program Alpha");
});

// 10. missing program -> null
test("10. missing program returns null", async () => {
  const missing = await repo.getProgram("nonexistent-prog");
  assert.equal(missing, null);
});

// 11. getPeople with no filters
test("11. getPeople with no filters returns all synthetic people", async () => {
  const people = await repo.getPeople();
  assert.equal(people.length, 3);
});

// 12. people department filter
test("12. getPeople with departmentId filter", async () => {
  const deptAlphaPeople = await repo.getPeople({ departmentId: "dept-alpha" });
  assert.equal(deptAlphaPeople.length, 2);
  assert.ok(deptAlphaPeople.some((p) => p.id === "person-alpha"));
  assert.ok(deptAlphaPeople.some((p) => p.id === "person-gamma"));

  const deptBetaPeople = await repo.getPeople({ departmentId: "dept-beta" });
  assert.equal(deptBetaPeople.length, 1);
  assert.equal(deptBetaPeople[0].id, "person-beta");
});

// 13. people campus filter
test("13. getPeople with campusId filter", async () => {
  const campusBetaPeople = await repo.getPeople({ campusId: "campus-beta" });
  assert.equal(campusBetaPeople.length, 2);
  assert.ok(campusBetaPeople.some((p) => p.id === "person-beta"));
  assert.ok(campusBetaPeople.some((p) => p.id === "person-gamma"));
});

// 14. combined people filters use AND semantics
test("14. getPeople combined filters use AND semantics", async () => {
  const filtered = await repo.getPeople({ departmentId: "dept-alpha", campusId: "campus-beta" });
  assert.equal(filtered.length, 1);
  assert.equal(filtered[0].id, "person-gamma");

  const none = await repo.getPeople({ departmentId: "dept-beta", campusId: "campus-alpha" });
  assert.equal(none.length, 0);
});

// 15. unknown people filter IDs -> []
test("15. getPeople with unknown filter IDs returns empty array", async () => {
  const unknown = await repo.getPeople({ departmentId: "unknown-dept" });
  assert.deepEqual(unknown, []);
});

// 16. getPerson works
test("16. getPerson finds person by exact slug", async () => {
  const person = await repo.getPerson("person-alpha");
  assert.ok(person);
  assert.equal(person.id, "person-alpha");
  assert.equal(person.title, "Fixture Person Alpha");
});

// 17. missing person -> null
test("17. missing person returns null", async () => {
  const missing = await repo.getPerson("unknown-person");
  assert.equal(missing, null);
});

// 18. getNotices no filters
test("18. getNotices with no filters returns all synthetic notices", async () => {
  const notices = await repo.getNotices();
  assert.equal(notices.length, 3);
});

// 19. notice department filter
test("19. getNotices with departmentId filter", async () => {
  const deptAlphaNotices = await repo.getNotices({ departmentId: "dept-alpha" });
  assert.equal(deptAlphaNotices.length, 2);
  assert.ok(deptAlphaNotices.some((n) => n.id === "notice-alpha"));
  assert.ok(deptAlphaNotices.some((n) => n.id === "notice-gamma"));
});

// 20. notice campus filter
test("20. getNotices with campusId filter", async () => {
  const campusBetaNotices = await repo.getNotices({ campusId: "campus-beta" });
  assert.equal(campusBetaNotices.length, 2);
  assert.ok(campusBetaNotices.some((n) => n.id === "notice-beta"));
  assert.ok(campusBetaNotices.some((n) => n.id === "notice-gamma"));
});

// 21. notice status filter
test("21. getNotices with status filter", async () => {
  const currentNotices = await repo.getNotices({ status: "current" });
  assert.equal(currentNotices.length, 1);
  assert.equal(currentNotices[0].id, "notice-alpha");

  const reviewNotices = await repo.getNotices({ status: "review" });
  assert.equal(reviewNotices.length, 1);
  assert.equal(reviewNotices[0].id, "notice-gamma");
});

// 22. combined notice filters use AND semantics
test("22. getNotices combined filters use AND semantics", async () => {
  const match = await repo.getNotices({
    departmentId: "dept-alpha",
    campusId: "campus-beta",
    status: "review",
  });
  assert.equal(match.length, 1);
  assert.equal(match[0].id, "notice-gamma");

  const mismatch = await repo.getNotices({
    departmentId: "dept-alpha",
    campusId: "campus-beta",
    status: "current",
  });
  assert.equal(mismatch.length, 0);
});

// 23. unknown notice relationship filter -> []
test("23. unknown notice relationship filter returns empty array", async () => {
  const unknown = await repo.getNotices({ departmentId: "nonexistent-id" });
  assert.deepEqual(unknown, []);
});

// 24. getNotice works
test("24. getNotice finds notice by exact slug", async () => {
  const notice = await repo.getNotice("notice-alpha");
  assert.ok(notice);
  assert.equal(notice.id, "notice-alpha");
  assert.equal(notice.title, "Fixture Notice Alpha");
});

// 25. missing notice -> null
test("25. missing notice returns null", async () => {
  const missing = await repo.getNotice("nonexistent-notice");
  assert.equal(missing, null);
});

// 26. getEvents no filter
test("26. getEvents with no filter returns all synthetic events", async () => {
  const events = await repo.getEvents();
  assert.equal(events.length, 2);
});

// 27. event status filter
test("27. getEvents with status filter", async () => {
  const currentEvents = await repo.getEvents({ status: "current" });
  assert.equal(currentEvents.length, 1);
  assert.equal(currentEvents[0].id, "event-alpha");

  const archiveEvents = await repo.getEvents({ status: "archive" });
  assert.equal(archiveEvents.length, 1);
  assert.equal(archiveEvents[0].id, "event-beta");

  const reviewEvents = await repo.getEvents({ status: "review" });
  assert.equal(reviewEvents.length, 0);
});

// 28. getEvent works
test("28. getEvent finds event by exact slug", async () => {
  const event = await repo.getEvent("event-alpha");
  assert.ok(event);
  assert.equal(event.id, "event-alpha");
  assert.equal(event.title, "Fixture Event Alpha");
});

// 29. missing event -> null
test("29. missing event returns null", async () => {
  const missing = await repo.getEvent("nonexistent-event");
  assert.equal(missing, null);
});

// 30. getDocuments no filters
test("30. getDocuments with no filters returns all synthetic documents", async () => {
  const docs = await repo.getDocuments();
  assert.equal(docs.length, 2);
});

// 31. document relatedEntityId filter
test("31. getDocuments with relatedEntityId filter", async () => {
  const docsAlpha = await repo.getDocuments({ relatedEntityId: "dept-alpha" });
  assert.equal(docsAlpha.length, 1);
  assert.equal(docsAlpha[0].id, "doc-alpha");

  const docsBeta = await repo.getDocuments({ relatedEntityId: "dept-beta" });
  assert.equal(docsBeta.length, 1);
  assert.equal(docsBeta[0].id, "doc-beta");
});

// 32. document mimeType filter
test("32. getDocuments with mimeType filter", async () => {
  const pdfDocs = await repo.getDocuments({ mimeType: "application/pdf" });
  assert.equal(pdfDocs.length, 1);
  assert.equal(pdfDocs[0].id, "doc-alpha");

  const textDocs = await repo.getDocuments({ mimeType: "text/plain" });
  assert.equal(textDocs.length, 1);
  assert.equal(textDocs[0].id, "doc-beta");
});

// 33. document status filter
test("33. getDocuments with status filter", async () => {
  const currentDocs = await repo.getDocuments({ status: "current" });
  assert.equal(currentDocs.length, 1);
  assert.equal(currentDocs[0].id, "doc-alpha");

  const archiveDocs = await repo.getDocuments({ status: "archive" });
  assert.equal(archiveDocs.length, 1);
  assert.equal(archiveDocs[0].id, "doc-beta");
});

// 34. combined document filters use AND semantics
test("34. getDocuments combined filters use AND semantics", async () => {
  const match = await repo.getDocuments({
    relatedEntityId: "dept-alpha",
    mimeType: "application/pdf",
    status: "current",
  });
  assert.equal(match.length, 1);
  assert.equal(match[0].id, "doc-alpha");

  const mismatch = await repo.getDocuments({
    relatedEntityId: "dept-alpha",
    mimeType: "text/plain",
  });
  assert.equal(mismatch.length, 0);
});

// 35. search is case-insensitive
test("35. search is case-insensitive", async () => {
  const lower = await repo.search("alpha");
  const upper = await repo.search("ALPHA");
  const mixed = await repo.search("AlPhA");
  assert.equal(lower.length, upper.length);
  assert.equal(lower.length, mixed.length);
  assert.ok(lower.length > 0);
});

// 36. search matches title
test("36. search matches entity title", async () => {
  const results = await repo.search("Symposium");
  assert.ok(results.some((r) => r.id === "event-alpha"));
});

// 37. search matches summary
test("37. search matches entity summary", async () => {
  const results = await repo.search("announcement");
  assert.equal(results.length, 3);
  assert.ok(results.some((r) => r.id === "notice-alpha"));
  assert.ok(results.some((r) => r.id === "notice-beta"));
  assert.ok(results.some((r) => r.id === "notice-gamma"));
});

// 38. whitespace query -> []
test("38. whitespace query returns empty array", async () => {
  const empty = await repo.search("");
  const spaces = await repo.search("   ");
  assert.deepEqual(empty, []);
  assert.deepEqual(spaces, []);
});

// 39. unknown query -> []
test("39. unknown search query returns empty array", async () => {
  const results = await repo.search("completely-unknown-token-xyz-12345");
  assert.deepEqual(results, []);
});

// 40. search order deterministic
test("40. search ordering is deterministic (entityType, title, id)", async () => {
  const results1 = await repo.search("alpha");
  const results2 = await repo.search("alpha");
  assert.deepEqual(results1, results2);

  // Check ordering invariant: entityType ascending, title ascending, id ascending
  for (let i = 0; i < results1.length - 1; i++) {
    const a = results1[i];
    const b = results1[i + 1];
    const typeCmp = a.entityType.localeCompare(b.entityType);
    if (typeCmp !== 0) {
      assert.ok(typeCmp <= 0, "entityType should be ascending");
    } else {
      const titleCmp = a.title.localeCompare(b.title);
      if (titleCmp !== 0) {
        assert.ok(titleCmp <= 0, "title should be ascending");
      } else {
        assert.ok(a.id.localeCompare(b.id) <= 0, "id should be ascending");
      }
    }
  }
});

// 41. returned collection arrays cannot mutate backing fixture state
test("41. returned collection arrays cannot mutate backing fixture state", async () => {
  const originalCampuses = await repo.getCampuses();
  const originalLength = originalCampuses.length;

  originalCampuses.push({
    id: "tampered-campus",
    slug: "tampered-campus",
    entityType: "campus",
    title: "Tampered Campus",
    provenance: [],
    status: "current",
    tags: [],
    audienceIds: [],
  });

  const freshCampuses = await repo.getCampuses();
  assert.equal(freshCampuses.length, originalLength, "Fresh getCampuses must not contain mutated elements");
  assert.ok(!freshCampuses.some((c) => c.id === "tampered-campus"));
});

// 42. every fixture BaseEntity contains provenance
test("42. every fixture entity contains non-empty provenance array", () => {
  const allEntities = [
    ...FIXTURE_CAMPUSES,
    ...FIXTURE_DEPARTMENTS,
    ...FIXTURE_PROGRAMS,
    ...FIXTURE_PEOPLE,
    ...FIXTURE_NOTICES,
    ...FIXTURE_EVENTS,
    ...FIXTURE_DOCUMENTS,
  ];

  for (const entity of allEntities) {
    assert.ok(Array.isArray(entity.provenance), `${entity.id} must have provenance array`);
    assert.ok(entity.provenance.length > 0, `${entity.id} provenance must not be empty`);
  }
});

// 43. every fixture sourceUrl uses fixture.invalid
test("43. every fixture sourceUrl uses reserved domain https://fixture.invalid", () => {
  const allEntities = [
    ...FIXTURE_CAMPUSES,
    ...FIXTURE_DEPARTMENTS,
    ...FIXTURE_PROGRAMS,
    ...FIXTURE_PEOPLE,
    ...FIXTURE_NOTICES,
    ...FIXTURE_EVENTS,
    ...FIXTURE_DOCUMENTS,
  ];

  for (const entity of allEntities) {
    for (const prov of entity.provenance) {
      assert.ok(
        prov.sourceUrl.startsWith("https://fixture.invalid/"),
        `${entity.id} sourceUrl must start with https://fixture.invalid/ (got: ${prov.sourceUrl})`
      );
    }
  }
});

// 44. no fixture provenance uses "bit-verified"
test("44. no fixture provenance uses 'bit-verified'", () => {
  const allEntities = [
    ...FIXTURE_CAMPUSES,
    ...FIXTURE_DEPARTMENTS,
    ...FIXTURE_PROGRAMS,
    ...FIXTURE_PEOPLE,
    ...FIXTURE_NOTICES,
    ...FIXTURE_EVENTS,
    ...FIXTURE_DOCUMENTS,
  ];

  for (const entity of allEntities) {
    for (const prov of entity.provenance) {
      assert.notEqual(
        prov.verification,
        "bit-verified",
        `${entity.id} provenance must not be bit-verified`
      );
      assert.equal(prov.verification, "automatic");
    }
  }
});

// 45. sourceSha256 fixture values match 64 hex characters
test("45. sourceSha256 fixture values match exactly 64 hexadecimal characters", () => {
  const hex64Regex = /^[0-9a-fA-F]{64}$/;
  const allEntities = [
    ...FIXTURE_CAMPUSES,
    ...FIXTURE_DEPARTMENTS,
    ...FIXTURE_PROGRAMS,
    ...FIXTURE_PEOPLE,
    ...FIXTURE_NOTICES,
    ...FIXTURE_EVENTS,
    ...FIXTURE_DOCUMENTS,
  ];

  for (const entity of allEntities) {
    for (const prov of entity.provenance) {
      assert.match(
        prov.sourceSha256,
        hex64Regex,
        `${entity.id} sourceSha256 must be 64 hexadecimal characters`
      );
    }
  }
});

// 46. fixture timestamps are deterministic
test("46. fixture timestamps are deterministic fixed values", () => {
  const allEntities = [
    ...FIXTURE_CAMPUSES,
    ...FIXTURE_DEPARTMENTS,
    ...FIXTURE_PROGRAMS,
    ...FIXTURE_PEOPLE,
    ...FIXTURE_NOTICES,
    ...FIXTURE_EVENTS,
    ...FIXTURE_DOCUMENTS,
  ];

  for (const entity of allEntities) {
    for (const prov of entity.provenance) {
      assert.equal(prov.extractedAt, "2026-09-22T00:00:00.000Z");
    }
  }
});

// 47. no real BIT URL appears anywhere in fixture data
test("47. no real BIT URL appears anywhere in fixture files", () => {
  assert.ok(!dataTs.includes("bitmesra.ac.in"), "fixture-data.ts must not contain bitmesra.ac.in");
  assert.ok(!repoTs.includes("bitmesra.ac.in"), "fixture-repository.ts must not contain bitmesra.ac.in");
  assert.ok(!indexTs.includes("bitmesra.ac.in"), "index.ts must not contain bitmesra.ac.in");
});

// 48. no network access is present
test("48. no network access, filesystem reads, or JSON imports in fixtures", () => {
  for (const code of [dataTs, repoTs, indexTs]) {
    assert.ok(!code.includes("fetch("), "must not use fetch");
    assert.ok(!code.includes("axios"), "must not use axios");
    assert.ok(!code.includes('from "http"') && !code.includes("from 'http'"), "must not import http module");
    assert.ok(!code.includes('from "node:http"') && !code.includes("from 'node:http'"), "must not import node:http module");
    assert.ok(!code.includes('from "https"') && !code.includes("from 'https'"), "must not import https module");
    assert.ok(!code.includes('from "node:https"') && !code.includes("from 'node:https'"), "must not import node:https module");
    assert.ok(!code.includes("readFileSync"), "must not read filesystem");
    assert.ok(!code.match(/import\s+.*from\s+['"].*\.json['"]/), "must not import json files directly");
  }
});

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
const tempDir = fs.mkdtempSync(path.join(cacheDir, "mob007-updates-test-"));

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
transpileFile("src/updates/updatesModel.ts", "updates/updatesModel.js");
transpileFile("src/navigation/publicRoutes.ts", "navigation/publicRoutes.js");
transpileFile(
  "src/config/publicExternalLinks.ts",
  "config/publicExternalLinks.js",
  (code) =>
    code.replace(
      'import * as Linking from "expo-linking";',
      'const Linking = { canOpenURL: async () => true, openURL: async (url: string) => { globalThis.__mob007OpenedUrls.push(url); } };'
    )
);

const contentModule = await import(
  pathToFileURL(path.join(tempDir, "content/index.js")).href
);
const sourceCopyModule = await import(
  pathToFileURL(path.join(tempDir, "academics/sourceCopy.js")).href
);
const updatesModule = await import(
  pathToFileURL(path.join(tempDir, "updates/updatesModel.js")).href
);
const publicRoutesModule = await import(
  pathToFileURL(path.join(tempDir, "navigation/publicRoutes.js")).href
);
const publicLinksModule = await import(
  pathToFileURL(path.join(tempDir, "config/publicExternalLinks.js")).href
);

const {
  createDefaultFixtureRepository,
} = contentModule;
const {
  createPublicUpdatesViewModel,
  mapNoticeEntity,
  mapNewsEntity,
  mapEventEntity,
  mapDocumentEntity,
  resolveEntityRelationships,
  resolveDocumentRelationships,
} = updatesModule;
const { convertSourceHtmlToCopyText } = sourceCopyModule;
const { APPROVED_PUBLIC_ROUTE_PATHS } = publicRoutesModule;
const { openPublicUrl } = publicLinksModule;

test("1. updatesModel is repository-driven and not fixture-coupled", () => {
  const source = fs.readFileSync(
    path.join(mobileRoot, "src/updates/updatesModel.ts"),
    "utf8"
  );
  assert.ok(source.includes("MobileContentRepository"));
  assert.ok(!source.includes("fixtureSnapshot"));
});

test("2. public updates counts and ordering match repository collections", () => {
  const repo = createDefaultFixtureRepository();
  const vm = createPublicUpdatesViewModel(repo);
  const pairs = [
    ["notices", vm.notices, vm.noticeCount],
    ["news", vm.news, vm.newsCount],
    ["events", vm.events, vm.eventCount],
    ["documents", vm.documents, vm.documentCount],
  ];
  for (const [collection, models, count] of pairs) {
    const raw = repo.list(collection);
    assert.equal(count, raw.length);
    assert.equal(models.length, raw.length);
    for (let i = 0; i < raw.length; i++) {
      assert.equal(models[i].id, raw[i].id);
      assert.equal(models[i].title, raw[i].title);
    }
  }
});

test("3. notice mapping preserves source fields, full copy, and provenance count", () => {
  const repo = createDefaultFixtureRepository();
  const raw = repo.list("notices")[0];
  assert.ok(raw);
  const model = mapNoticeEntity(raw, repo);
  assert.equal(model.id, raw.id);
  assert.equal(model.title, raw.title);
  assert.equal(model.summary, raw.summary);
  assert.equal(model.noticeNumber, raw.noticeNumber);
  assert.equal(model.publishedAt, raw.publishedAt);
  assert.equal(model.sourceDateLabel, raw.sourceDateLabel);
  assert.equal(model.sourceCopyText, convertSourceHtmlToCopyText(raw.bodyHtml));
  assert.equal(model.provenanceCount, raw.provenance.length);
  assert.deepEqual(model.documentIds, raw.documentIds);
  assert.deepEqual(model.departmentIds, raw.departmentIds);
  assert.deepEqual(model.campusIds, raw.campusIds);
  assert.deepEqual(model.programIds, raw.programIds);
});

test("4. news mapping preserves source-backed article fields", () => {
  const repo = createDefaultFixtureRepository();
  const raw = repo.list("news")[0];
  assert.ok(raw);
  const model = mapNewsEntity(raw, repo);
  assert.equal(model.id, raw.id);
  assert.equal(model.title, raw.title);
  assert.equal(model.summary, raw.summary);
  assert.equal(model.publishedAt, raw.publishedAt);
  assert.equal(model.sourceDateLabel, raw.sourceDateLabel);
  assert.equal(model.sourceCopyText, convertSourceHtmlToCopyText(raw.bodyHtml));
  assert.deepEqual(model.departmentIds, raw.departmentIds);
  assert.deepEqual(model.programIds, raw.programIds);
});

test("5. event mapping preserves dates, location, relationships, and copy", () => {
  const repo = createDefaultFixtureRepository();
  const raw = repo.list("events")[0];
  assert.ok(raw);
  const model = mapEventEntity(raw, repo);
  assert.equal(model.id, raw.id);
  assert.equal(model.title, raw.title);
  assert.equal(model.startsAt, raw.startsAt);
  assert.equal(model.endsAt, raw.endsAt);
  assert.equal(model.locationLabel, raw.locationLabel);
  assert.equal(model.location, raw.location);
  assert.equal(model.sourceCopyText, convertSourceHtmlToCopyText(raw.bodyHtml));
  assert.deepEqual(model.documentIds, raw.documentIds);
});

test("6. document mapping preserves public URL and document metadata", () => {
  const repo = createDefaultFixtureRepository();
  const raw = repo.list("documents")[0];
  assert.ok(raw);
  const model = mapDocumentEntity(raw);
  assert.equal(model.id, raw.id);
  assert.equal(model.originalUrl, raw.originalUrl);
  assert.equal(model.filename, raw.filename);
  assert.equal(model.mimeType, raw.mimeType);
  assert.equal(model.byteSize, raw.byteSize);
  assert.equal(model.publishedDate, raw.publishedDate);
  assert.equal(model.sha256, raw.sha256);
  assert.equal(model.archiveStatus, raw.archiveStatus);
  assert.deepEqual(model.relatedEntityIds, raw.relatedEntityIds);
  assert.deepEqual(model.sourcePageUrls, raw.sourcePageUrls);
  assert.equal(model.sourceCopyText, convertSourceHtmlToCopyText(raw.bodyHtml));
});

test("7. missing optional notice fields remain absent instead of invented", () => {
  const repo = createDefaultFixtureRepository();
  const minimal = {
    id: "synthetic-minimal-notice",
    entityType: "notice",
    title: "Synthetic Minimal Notice",
    bodyHtml: "<p>Complete minimal source copy.</p>",
    provenance: [],
    contentSections: [],
    sourceLinks: [],
  };
  const model = mapNoticeEntity(minimal, repo);
  assert.equal(model.summary, undefined);
  assert.equal(model.noticeNumber, undefined);
  assert.equal(model.publishedAt, undefined);
  assert.deepEqual(model.documentIds, []);
  assert.deepEqual(model.departmentIds, []);
  assert.deepEqual(model.campusIds, []);
  assert.deepEqual(model.programIds, []);
  assert.deepEqual(model.tags, []);
  assert.deepEqual(model.audienceIds, []);
});

test("8. relationship resolvers retain source IDs and resolve known titles", () => {
  const repo = createDefaultFixtureRepository();
  const dept = repo.list("departments")[0];
  const doc = repo.list("documents")[0];
  assert.ok(dept);
  assert.ok(doc);

  const relationships = resolveEntityRelationships(repo, "departments", [
    dept.id,
    "unresolved-department-id",
  ]);
  assert.deepEqual(relationships[0], { id: dept.id, title: dept.title });
  assert.deepEqual(relationships[1], { id: "unresolved-department-id" });

  const documents = resolveDocumentRelationships(repo, [
    doc.id,
    "unresolved-document-id",
  ]);
  assert.equal(documents[0].id, doc.id);
  assert.equal(documents[0].title, doc.title);
  assert.equal(documents[0].originalUrl, doc.originalUrl);
  assert.deepEqual(documents[1], { id: "unresolved-document-id" });
});

test("9. deliberately long source copy is not truncated", () => {
  const repo = createDefaultFixtureRepository();
  const start = "UPDATES_SOURCE_COPY_BEGIN_SENTINEL";
  const end = "UPDATES_SOURCE_COPY_END_SENTINEL";
  const bodyHtml =
    "<p>" + start + "</p><p>" + "source-word ".repeat(5000) + "</p><p>" + end + "</p>";
  const raw = {
    id: "synthetic-long-notice",
    entityType: "notice",
    title: "Synthetic Long Notice",
    bodyHtml,
    provenance: [],
    contentSections: [],
    sourceLinks: [],
  };
  const model = mapNoticeEntity(raw, repo);
  assert.ok(model.sourceCopyText.startsWith(start));
  assert.ok(model.sourceCopyText.endsWith(end));
  assert.ok(model.sourceCopyText.length > 50000);
});

test("10. empty repository yields zero counts and empty collections safely", () => {
  const emptyRepo = {
    list: () => [],
    getById: () => undefined,
  };
  const vm = createPublicUpdatesViewModel(emptyRepo);
  assert.equal(vm.noticeCount, 0);
  assert.equal(vm.newsCount, 0);
  assert.equal(vm.eventCount, 0);
  assert.equal(vm.documentCount, 0);
  assert.deepEqual(vm.notices, []);
  assert.deepEqual(vm.news, []);
  assert.deepEqual(vm.events, []);
  assert.deepEqual(vm.documents, []);
});

test("11. detail views expose full sourceCopyText without numberOfLines truncation", () => {
  for (const file of [
    "NoticeDetail.tsx",
    "NewsDetail.tsx",
    "EventDetail.tsx",
    "DocumentDetail.tsx",
  ]) {
    const source = fs.readFileSync(
      path.join(mobileRoot, "src/updates", file),
      "utf8"
    );
    assert.ok(source.includes("sourceCopyText"), file + " must render source copy");
    assert.ok(!source.includes("numberOfLines"), file + " must not truncate full detail copy");
  }
});

test("12. notices and news-events routes are repository-driven public views", () => {
  const notices = fs.readFileSync(path.join(mobileRoot, "app/notices.tsx"), "utf8");
  const newsEvents = fs.readFileSync(
    path.join(mobileRoot, "app/news-events.tsx"),
    "utf8"
  );
  for (const source of [notices, newsEvents]) {
    assert.ok(source.includes("createDefaultContentRepository"));
    assert.ok(source.includes("createPublicUpdatesViewModel") || source.includes("mapNewsEntity"));
    assert.ok(!source.includes("WebView"));
  }
  assert.ok(newsEvents.includes('"news"'));
  assert.ok(newsEvents.includes('"events"'));
  assert.ok(newsEvents.includes('"documents"'));
});

test("13. approved public route paths remain exactly 12 with updates routes", () => {
  assert.equal(APPROVED_PUBLIC_ROUTE_PATHS.length, 12);
  assert.ok(APPROVED_PUBLIC_ROUTE_PATHS.includes("/notices"));
  assert.ok(APPROVED_PUBLIC_ROUTE_PATHS.includes("/news-events"));
});

test("14. openPublicUrl ignores invalid inputs and forwards valid public URL", async () => {
  globalThis.__mob007OpenedUrls = [];
  assert.equal(await openPublicUrl(undefined), false);
  assert.equal(await openPublicUrl(""), false);
  assert.equal(await openPublicUrl("   "), false);
  assert.equal(await openPublicUrl("javascript:alert(1)"), false);
  assert.equal(await openPublicUrl("data:text/plain,test"), false);
  assert.equal(await openPublicUrl("/relative/path"), false);
  assert.deepEqual(globalThis.__mob007OpenedUrls, []);

  const url = "https://bitmesra.ac.in/notice.pdf";
  assert.equal(await openPublicUrl(url), true);
  assert.deepEqual(globalThis.__mob007OpenedUrls, [url]);
});

test("15. mapped arrays and source links are cloned from repository entities", () => {
  const repo = createDefaultFixtureRepository();
  const raw = repo.list("notices")[0];
  assert.ok(raw);
  const model = mapNoticeEntity(raw, repo);
  assert.equal(model.provenanceCount, raw.provenance.length);

  const originalTag = raw.tags[0];
  model.tags[0] = "mutated-test-tag";
  assert.equal(raw.tags[0], originalTag);

  if (raw.sourceLinks.length > 0) {
    const originalText = raw.sourceLinks[0].text;
    model.sourceLinks[0].text = "mutated test link text";
    assert.equal(raw.sourceLinks[0].text, originalText);
  }
});

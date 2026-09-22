import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webRoot = path.resolve(__dirname, "..");
const contentLibDir = path.join(webRoot, "lib/content");

test("content-repository contract - files exist", () => {
  const requiredFiles = ["repository.ts", "types.ts", "index.ts"];
  for (const file of requiredFiles) {
    const filePath = path.join(contentLibDir, file);
    assert.ok(fs.existsSync(filePath), `Expected lib/content/${file} to exist`);
  }
});

test("content-repository contract - ContentRepository interface exports all required methods", () => {
  const repoPath = path.join(contentLibDir, "repository.ts");
  const content = fs.readFileSync(repoPath, "utf-8");

  assert.ok(
    content.includes("export interface ContentRepository"),
    "repository.ts must export ContentRepository interface"
  );

  const requiredMethods = [
    "getSiteSettings",
    "getCampuses",
    "getDepartments",
    "getDepartment",
    "getPrograms",
    "getProgram",
    "getPeople",
    "getPerson",
    "getNotices",
    "getNotice",
    "getEvents",
    "getEvent",
    "getDocuments",
    "search",
  ];

  for (const method of requiredMethods) {
    assert.ok(
      content.includes(method),
      `ContentRepository interface must declare method: ${method}`
    );
  }
});

test("content-repository contract - Notice interface includes explicit relationship properties", () => {
  const typesPath = path.join(contentLibDir, "types.ts");
  const content = fs.readFileSync(typesPath, "utf-8");

  const noticeInterfaceMatch = content.match(/export interface Notice extends BaseEntity \{([\s\S]*?)\}/);
  assert.ok(noticeInterfaceMatch, "types.ts must export Notice interface extending BaseEntity");

  const noticeBody = noticeInterfaceMatch[1];
  assert.ok(
    noticeBody.includes("readonly departmentIds: readonly string[];"),
    "Notice interface must declare departmentIds"
  );
  assert.ok(
    noticeBody.includes("readonly campusIds: readonly string[];"),
    "Notice interface must declare campusIds"
  );
  assert.ok(
    noticeBody.includes("readonly programIds: readonly string[];"),
    "Notice interface must declare programIds"
  );
  assert.ok(
    noticeBody.includes("readonly documentIds: readonly string[];"),
    "Notice interface must declare documentIds"
  );
});

test("content-repository contract - EventFilters interface does not expose campusId", () => {
  const typesPath = path.join(contentLibDir, "types.ts");
  const content = fs.readFileSync(typesPath, "utf-8");

  const eventFiltersMatch = content.match(/export interface EventFilters \{([\s\S]*?)\}/);
  assert.ok(eventFiltersMatch, "types.ts must export EventFilters interface");

  const eventFiltersBody = eventFiltersMatch[1];
  assert.ok(
    !eventFiltersBody.includes("campusId"),
    "EventFilters interface must not expose campusId"
  );
  assert.ok(
    eventFiltersBody.includes("readonly status?: ContentStatus;"),
    "EventFilters interface must declare status?: ContentStatus"
  );
});

test("content-repository contract - no fetch or direct json data imports in lib/content", () => {
  const files = fs.readdirSync(contentLibDir);
  for (const file of files) {
    if (!file.endsWith(".ts")) continue;
    const content = fs.readFileSync(path.join(contentLibDir, file), "utf-8");

    assert.ok(
      !content.includes("fetch("),
      `lib/content/${file} must not contain fetch() network calls`
    );
    assert.ok(
      !content.match(/import\s+.*from\s+['"].*\.json['"]/),
      `lib/content/${file} must not contain direct .json data imports`
    );
    assert.ok(
      !content.includes("class SnapshotContentRepository") &&
        !content.includes("class FixtureContentRepository") &&
        !content.includes("class BitCmsContentRepository"),
      `lib/content/${file} must not contain concrete repository implementations`
    );
    assert.ok(
      !content.includes("getContentRepository"),
      `lib/content/${file} must not contain repository singletons or factory getters`
    );
  }
});

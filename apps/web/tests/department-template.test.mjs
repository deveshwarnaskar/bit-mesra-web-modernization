import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import ts from "typescript";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webRoot = path.resolve(__dirname, "..");
const cacheRoot = path.join(webRoot, "node_modules/.cache");
fs.mkdirSync(cacheRoot, { recursive: true });
const tempDir = fs.mkdtempSync(
  path.join(cacheRoot, "web012-department-test-")
);

process.on("exit", () => {
  try {
    fs.rmSync(tempDir, { recursive: true, force: true });
  } catch {}
});

function transpile(sourceRelative, outputRelative) {
  const sourcePath = path.join(webRoot, sourceRelative);
  const outputPath = path.join(tempDir, outputRelative);
  const source = fs.readFileSync(sourcePath, "utf8");
  const output = ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      target: ts.ScriptTarget.ES2022,
      esModuleInterop: true,
      jsx: ts.JsxEmit.ReactJSX,
    },
    fileName: sourcePath,
  }).outputText;
  fs.mkdirSync(path.dirname(outputPath), { recursive: true });
  fs.writeFileSync(outputPath, output, "utf8");
}

transpile("lib/content/types.ts", "lib/content/types.js");
transpile("lib/content/repository.ts", "lib/content/repository.js");
transpile(
  "lib/content/fixtures/fixture-data.ts",
  "lib/content/fixtures/fixture-data.js"
);
transpile(
  "lib/content/fixtures/fixture-repository.ts",
  "lib/content/fixtures/fixture-repository.js"
);
transpile("lib/content/department.ts", "lib/content/department.js");
transpile(
  "components/entity/SanitizedHtml.tsx",
  "components/entity/SanitizedHtml.js"
);

const requireFromTemp = createRequire(
  path.join(tempDir, "department-test-entry.cjs")
);
const { FixtureContentRepository } = requireFromTemp(
  "./lib/content/fixtures/fixture-repository.js"
);
const { getDepartmentPageContent } = requireFromTemp(
  "./lib/content/department.js"
);
const { sanitizeRepositoryHtml } = requireFromTemp(
  "./components/entity/SanitizedHtml.js"
);

const routePath = path.join(
  webRoot,
  "app/academics/departments/[slug]/page.tsx"
);
const detailPath = path.join(
  webRoot,
  "components/department/DepartmentDetail.tsx"
);
const sanitizerPath = path.join(
  webRoot,
  "components/entity/SanitizedHtml.tsx"
);
const academicDiscoveryPath = path.join(
  webRoot,
  "components/home/AcademicDiscovery.tsx"
);

const routeSource = fs.readFileSync(routePath, "utf8");
const detailSource = fs.readFileSync(detailPath, "utf8");
const sanitizerSource = fs.readFileSync(sanitizerPath, "utf8");
const academicDiscoverySource = fs.readFileSync(
  academicDiscoveryPath,
  "utf8"
);

test("1. department model resolves all WEB-012 relationship families", async () => {
  const repository = new FixtureContentRepository();
  const content = await getDepartmentPageContent(
    repository,
    "dept-alpha"
  );

  assert.ok(content);
  assert.equal(content.department.id, "dept-alpha");
  assert.deepEqual(
    content.campuses.map((item) => item.id),
    ["campus-alpha"]
  );
  assert.deepEqual(
    content.programs.map((item) => item.id),
    ["prog-alpha"]
  );
  assert.deepEqual(
    content.people.map((item) => item.id),
    ["person-alpha", "person-gamma"]
  );
  assert.deepEqual(
    content.notices.map((item) => item.id),
    ["notice-gamma", "notice-alpha"]
  );
  assert.deepEqual(
    content.documents.map((item) => item.id),
    ["doc-alpha"]
  );
});

test("2. department model handles unknown slugs and freezes relation arrays", async () => {
  const repository = new FixtureContentRepository();
  assert.equal(
    await getDepartmentPageContent(repository, "missing-department"),
    null
  );

  const content = await getDepartmentPageContent(
    repository,
    "dept-beta"
  );
  assert.ok(content);
  for (const collection of [
    content.campuses,
    content.programs,
    content.people,
    content.notices,
    content.documents,
  ]) {
    assert.equal(Object.isFrozen(collection), true);
  }
});

test("3. dynamic department route has static params, metadata, and 404 handling", () => {
  for (const expected of [
    "generateStaticParams",
    "generateMetadata",
    "notFound()",
    "FixtureContentRepository",
    "getDepartmentPageContent",
    "DepartmentDetail",
    "dynamicParams = false",
  ]) {
    assert.ok(routeSource.includes(expected), expected);
  }
});

test("4. department detail reuses entity primitives and review-mode provenance", () => {
  for (const expected of [
    "PageHeader",
    "MetadataRow",
    "ContentSection",
    "DocumentList",
    "SanitizedHtml",
    "ReviewModePanel",
    "Related programmes",
    "Department notices",
  ]) {
    assert.ok(detailSource.includes(expected), expected);
  }
  assert.ok(!detailSource.includes("dangerouslySetInnerHTML"));
});

test("5. centralized sanitizer is the only WEB-012 raw-HTML boundary", () => {
  assert.ok(sanitizerSource.includes('from "sanitize-html"'));
  assert.ok(sanitizerSource.includes("dangerouslySetInnerHTML"));
  assert.ok(sanitizerSource.includes('"http"'));
  assert.ok(sanitizerSource.includes('"https"'));
  assert.ok(sanitizerSource.includes('"mailto"'));
  assert.ok(sanitizerSource.includes('"tel"'));
  assert.ok(!sanitizerSource.includes('"javascript"'));
  assert.ok(!sanitizerSource.includes('"data"'));
  assert.ok(!routeSource.includes("dangerouslySetInnerHTML"));
});

test("6. sanitizer removes executable HTML while preserving safe copy", () => {
  const sanitized = sanitizeRepositoryHtml(
    '<p onclick="alert(1)">Safe <strong>copy</strong></p>' +
      '<script>alert(2)</script>' +
      '<a href="javascript:alert(3)" target="_blank">Bad link</a>' +
      '<a href="https://example.invalid/source" target="_blank">Good link</a>'
  );

  assert.ok(sanitized.includes("<p>Safe <strong>copy</strong></p>"));
  assert.ok(!sanitized.includes("<script"));
  assert.ok(!sanitized.includes("onclick"));
  assert.ok(!sanitized.includes("javascript:"));
  assert.ok(
    sanitized.includes(
      'href="https://example.invalid/source" target="_blank" rel="noopener noreferrer"'
    )
  );
});

test("7. homepage department cards deep-link to department detail routes", () => {
  assert.ok(
    academicDiscoverySource.includes(
      "href={`/academics/departments/${dept.slug}`}"
    )
  );
});

test("8. WEB-012 surface adds no network/auth/private-ERP implementation", () => {
  const combined = [
    routeSource,
    detailSource,
    fs.readFileSync(
      path.join(webRoot, "lib/content/department.ts"),
      "utf8"
    ),
  ].join("\n");

  for (const forbidden of [
    "fetch(",
    "axios",
    "WebView",
    "password",
    "authToken",
    "JSESSIONID",
    "document.cookie",
  ]) {
    assert.ok(
      !combined.includes(forbidden),
      `WEB-012 must not include ${forbidden}`
    );
  }
});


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
const repoRoot = path.resolve(webRoot, "../..");
const cacheRoot = path.join(webRoot, "node_modules/.cache");
fs.mkdirSync(cacheRoot, { recursive: true });
const tempDir = fs.mkdtempSync(
  path.join(cacheRoot, "web013-program-test-")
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
transpile("lib/content/program.ts", "lib/content/program.js");

const requireFromTemp = createRequire(
  path.join(tempDir, "program-test-entry.cjs")
);
const { FixtureContentRepository } = requireFromTemp(
  "./lib/content/fixtures/fixture-repository.js"
);
const { getProgramPageContent } = requireFromTemp(
  "./lib/content/program.js"
);

const routePath = path.join(
  webRoot,
  "app/academics/programs/[slug]/page.tsx"
);
const detailPath = path.join(
  webRoot,
  "components/program/ProgramDetail.tsx"
);
const typesPath = path.join(webRoot, "lib/content/types.ts");
const fixturePath = path.join(
  webRoot,
  "lib/content/fixtures/fixture-data.ts"
);
const academicDiscoveryPath = path.join(
  webRoot,
  "components/home/AcademicDiscovery.tsx"
);
const sharedProgramSchemaPath = path.join(
  repoRoot,
  "packages/contracts/schemas/v1/program.schema.json"
);

const routeSource = fs.readFileSync(routePath, "utf8");
const detailSource = fs.readFileSync(detailPath, "utf8");
const typesSource = fs.readFileSync(typesPath, "utf8");
const fixtureSource = fs.readFileSync(fixturePath, "utf8");
const academicDiscoverySource = fs.readFileSync(
  academicDiscoveryPath,
  "utf8"
);
const sharedProgramSchema = JSON.parse(
  fs.readFileSync(sharedProgramSchemaPath, "utf8")
);

test("1. web Program type exposes approved shared-contract programme facts", () => {
  for (const field of [
    "contentSections",
    "sourceLinks",
    "departmentIds",
    "campusIds",
    "degreeLevel",
    "duration",
    "programCode",
    "intake",
    "objectivesHtml",
    "outcomesHtml",
  ]) {
    assert.ok(
      sharedProgramSchema.allOf[1].properties[field],
      `shared schema missing ${field}`
    );
    assert.ok(typesSource.includes(field), `web type missing ${field}`);
  }
});

test("2. synthetic programme fixture exercises facts and eligibility section", async () => {
  const repository = new FixtureContentRepository();
  const program = await repository.getProgram("prog-alpha");

  assert.ok(program);
  assert.equal(program.programCode, "FIX-UG-A");
  assert.equal(program.degreeLevel, "ug");
  assert.equal(program.duration, "4 synthetic years");
  assert.equal(program.intake, 60);
  assert.deepEqual(program.departmentIds, ["dept-alpha"]);
  assert.deepEqual(program.campusIds, ["campus-alpha"]);
  assert.equal(program.contentSections.length, 2);
  assert.equal(program.contentSections[1].heading, "Eligibility");
  assert.ok(program.objectivesHtml?.includes("Synthetic objectives"));
  assert.ok(program.outcomesHtml?.includes("Synthetic outcomes"));
  assert.ok(
    program.sourceLinks[0]?.url.startsWith("https://fixture.invalid/")
  );
});

test("3. programme model resolves departments, campuses, and documents", async () => {
  const repository = new FixtureContentRepository();
  const content = await getProgramPageContent(repository, "prog-alpha");

  assert.ok(content);
  assert.equal(content.program.id, "prog-alpha");
  assert.deepEqual(
    content.departments.map((item) => item.id),
    ["dept-alpha"]
  );
  assert.deepEqual(
    content.campuses.map((item) => item.id),
    ["campus-alpha"]
  );
  assert.deepEqual(
    content.documents.map((item) => item.id),
    ["doc-alpha"]
  );

  assert.equal(Object.isFrozen(content.departments), true);
  assert.equal(Object.isFrozen(content.campuses), true);
  assert.equal(Object.isFrozen(content.documents), true);
});

test("4. programme model returns null for unknown slug", async () => {
  const repository = new FixtureContentRepository();
  assert.equal(
    await getProgramPageContent(repository, "missing-programme"),
    null
  );
});

test("5. dynamic programme route has SSG metadata and 404 handling", () => {
  for (const expected of [
    "generateStaticParams",
    "generateMetadata",
    "dynamicParams = false",
    "notFound()",
    "FixtureContentRepository",
    "getProgramPageContent",
    "ProgramDetail",
  ]) {
    assert.ok(routeSource.includes(expected), expected);
  }
});

test("6. programme detail renders facts, ordered sections, relations, and provenance", () => {
  for (const expected of [
    "PageHeader",
    "MetadataRow",
    "ContentSection",
    "SanitizedHtml",
    "DocumentList",
    "RelatedLinks",
    "ReviewModePanel",
    "Programme code",
    "Related departments",
    "Objectives",
    "Outcomes",
    "contentSections",
  ]) {
    assert.ok(detailSource.includes(expected), expected);
  }
  assert.ok(!detailSource.includes("dangerouslySetInnerHTML"));
});

test("7. programme fixtures remain synthetic and contain no real BIT URL", () => {
  const programBlock = fixtureSource.slice(
    fixtureSource.indexOf("export const FIXTURE_PROGRAMS"),
    fixtureSource.indexOf("/**\n * Synthetic faculty")
  );
  assert.ok(programBlock.includes("fixture.invalid"));
  assert.ok(!programBlock.includes("bitmesra.ac.in"));
  assert.ok(!programBlock.includes("erpportal"));
});

test("8. homepage programme cards deep-link to programme detail routes", () => {
  assert.ok(
    academicDiscoverySource.includes(
      "href={`/academics/programs/${prog.slug}`}"
    )
  );
});

test("9. WEB-013 adds no network/auth/private-ERP implementation", () => {
  const combined = [
    routeSource,
    detailSource,
    fs.readFileSync(
      path.join(webRoot, "lib/content/program.ts"),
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
      `WEB-013 must not include ${forbidden}`
    );
  }
});


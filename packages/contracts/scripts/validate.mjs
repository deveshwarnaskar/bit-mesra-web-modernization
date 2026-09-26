import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const packageRoot = path.resolve(__dirname, "..");

function fail(message) {
  console.error(`VALIDATION FAILED: ${message}`);
  process.exit(1);
}

// 1. Load manifest.json
const manifestPath = path.join(packageRoot, "manifest.json");
if (!fs.existsSync(manifestPath)) {
  fail("manifest.json does not exist at package root");
}

let manifest;
try {
  const raw = fs.readFileSync(manifestPath, "utf-8");
  manifest = JSON.parse(raw);
} catch (err) {
  fail(`Failed to parse manifest.json: ${err.message}`);
}

// 2. Validate manifest structure
if (typeof manifest !== "object" || manifest === null || Array.isArray(manifest)) {
  fail("manifest.json must be a JSON object");
}

if (typeof manifest.contractVersion !== "number" || manifest.contractVersion < 1) {
  fail("manifest.json contractVersion must be a positive integer");
}

if (manifest.jsonSchemaDraft !== "2020-12") {
  fail(`manifest.json jsonSchemaDraft must be "2020-12", got "${manifest.jsonSchemaDraft}"`);
}

if (!Array.isArray(manifest.schemas) || manifest.schemas.length === 0) {
  fail("manifest.json schemas must be a non-empty array of schema relative paths");
}

// Deterministic ordering: manifest.schemas must be sorted alphabetically
const sortedSchemas = [...manifest.schemas].sort();
for (let i = 0; i < manifest.schemas.length; i++) {
  if (manifest.schemas[i] !== sortedSchemas[i]) {
    fail(`manifest.json schemas must be deterministically sorted. First out-of-order entry at index ${i}: "${manifest.schemas[i]}", expected "${sortedSchemas[i]}"`);
  }
}

// Check for duplicates in manifest.schemas
const manifestSchemaSet = new Set(manifest.schemas);
if (manifestSchemaSet.size !== manifest.schemas.length) {
  fail("manifest.json schemas array contains duplicate paths");
}

// Ensure every schema file on disk in schemas/ is in manifest.schemas
function findSchemaFiles(dir, fileList = []) {
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  for (const entry of entries) {
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      findSchemaFiles(fullPath, fileList);
    } else if (entry.isFile() && entry.name.endsWith(".schema.json")) {
      const rel = path.relative(packageRoot, fullPath).replace(/\\/g, "/");
      fileList.push(rel);
    }
  }
  return fileList;
}

const diskSchemas = findSchemaFiles(path.join(packageRoot, "schemas"));
for (const diskRel of diskSchemas) {
  if (!manifestSchemaSet.has(diskRel)) {
    fail(`Schema file on disk "${diskRel}" is not listed in manifest.json`);
  }
}

// Expected core entity schemas definition
const EXPECTED_CORE_SCHEMAS = {
  "schemas/v1/campus.schema.json": {
    entityType: "campus",
    isContentBearing: true,
    relationships: ["departmentIds", "programIds", "noticeIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
  "schemas/v1/department.schema.json": {
    entityType: "department",
    isContentBearing: true,
    relationships: ["campusIds", "programIds", "personIds", "noticeIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
  "schemas/v1/program.schema.json": {
    entityType: "program",
    isContentBearing: true,
    relationships: ["departmentIds", "campusIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
  "schemas/v1/person.schema.json": {
    entityType: "person",
    isContentBearing: true,
    relationships: ["departmentIds", "campusIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
  "schemas/v1/notice.schema.json": {
    entityType: "notice",
    isContentBearing: true,
    relationships: ["documentIds", "departmentIds", "campusIds", "programIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
  "schemas/v1/event.schema.json": {
    entityType: "event",
    isContentBearing: true,
    relationships: ["departmentIds", "campusIds", "documentIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
  "schemas/v1/news.schema.json": {
    entityType: "news",
    isContentBearing: true,
    relationships: ["departmentIds", "campusIds", "programIds", "documentIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
  "schemas/v1/document.schema.json": {
    entityType: "document",
    isContentBearing: false, // Binary documents do NOT require body HTML
    relationships: ["relatedEntityIds", "sourcePageUrls"],
    requiredProps: ["originalUrl"]
  },
  "schemas/v1/generic-page.schema.json": {
    entityType: "generic-page",
    isContentBearing: true,
    relationships: ["departmentIds", "campusIds", "documentIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  }
};

const commonSchemaRelPath = "schemas/v1/common.schema.json";
if (!manifest.schemas.includes(commonSchemaRelPath)) {
  fail(`Manifest must include "${commonSchemaRelPath}"`);
}

for (const coreRelPath of Object.keys(EXPECTED_CORE_SCHEMAS)) {
  if (!manifest.schemas.includes(coreRelPath)) {
    fail(`Missing expected core schema in manifest: "${coreRelPath}"`);
  }
}

const expectedTotalSchemas = 1 + Object.keys(EXPECTED_CORE_SCHEMAS).length;
if (manifest.schemas.length !== expectedTotalSchemas) {
  fail(`manifest.json schemas count mismatch: expected ${expectedTotalSchemas}, got ${manifest.schemas.length}`);
}

// 3. Validate manifest paths and load schemas
const seenIds = new Set();
const seenEntityTypes = new Set();
const loadedSchemas = new Map();
const schemaRawTexts = new Map();

for (const relativePath of manifest.schemas) {
  if (typeof relativePath !== "string" || relativePath.trim().length === 0) {
    fail(`Schema entry must be a non-empty string, got: ${JSON.stringify(relativePath)}`);
  }

  // Reject absolute paths, windows separators, or parent escapes
  if (path.isAbsolute(relativePath)) {
    fail(`Schema path "${relativePath}" must be a relative path, not absolute`);
  }
  if (relativePath.includes("\\")) {
    fail(`Schema path "${relativePath}" must use POSIX slashes (/), not backslashes`);
  }
  if (relativePath.startsWith("./") || relativePath.startsWith("../") || relativePath.includes("/../")) {
    fail(`Schema path "${relativePath}" must be a normalized clean relative path without dot-segments`);
  }

  const fullPath = path.join(packageRoot, relativePath);
  if (!fs.existsSync(fullPath)) {
    fail(`Schema file does not exist at "${relativePath}" (resolved: ${fullPath})`);
  }

  const raw = fs.readFileSync(fullPath, "utf-8");
  schemaRawTexts.set(relativePath, raw);

  let schema;
  try {
    schema = JSON.parse(raw);
  } catch (err) {
    fail(`Failed to parse JSON in "${relativePath}": ${err.message}`);
  }

  if (typeof schema !== "object" || schema === null || Array.isArray(schema)) {
    fail(`Schema in "${relativePath}" must be a JSON object`);
  }

  // Check $schema Draft 2020-12
  if (schema.$schema !== "https://json-schema.org/draft/2020-12/schema") {
    fail(`Schema in "${relativePath}" must specify "$schema": "https://json-schema.org/draft/2020-12/schema", got "${schema.$schema}"`);
  }

  // Check $id format and uniqueness
  if (typeof schema.$id !== "string" || !schema.$id.startsWith("urn:bit-mesra-modernization:contracts:v1:")) {
    fail(`Schema in "${relativePath}" must have a stable $id starting with "urn:bit-mesra-modernization:contracts:v1:", got "${schema.$id}"`);
  }

  if (seenIds.has(schema.$id)) {
    fail(`Duplicate schema $id detected: "${schema.$id}" in "${relativePath}"`);
  }
  seenIds.add(schema.$id);

  loadedSchemas.set(relativePath, schema);
}

// 4. Verify common.schema.json and its required $defs (CONTRACT-001 foundation)
const commonSchema = loadedSchemas.get(commonSchemaRelPath);
if (!commonSchema) {
  fail(`Manifest must include "${commonSchemaRelPath}"`);
}

if (typeof commonSchema.$defs !== "object" || commonSchema.$defs === null) {
  fail("common.schema.json must contain a \"$defs\" object");
}

const requiredDefs = [
  "verificationState",
  "contentStatus",
  "sourceProvenance",
  "baseEntity",
  "contentSection",
  "sourceLink",
  "contentPayload"
];
for (const defName of requiredDefs) {
  if (!commonSchema.$defs[defName]) {
    fail(`common.schema.json $defs is missing required definition: "${defName}"`);
  }
}

// Verification of verificationState
const verificationState = commonSchema.$defs.verificationState;
if (verificationState.type !== "string") {
  fail("verificationState must have type 'string'");
}
const expectedVerificationStates = ["automatic", "human-reviewed", "bit-verified"];
if (
  !Array.isArray(verificationState.enum) ||
  verificationState.enum.length !== expectedVerificationStates.length ||
  !expectedVerificationStates.every((v) => verificationState.enum.includes(v))
) {
  fail(`verificationState enum must contain exactly [${expectedVerificationStates.join(", ")}]`);
}

// Verification of contentStatus
const contentStatus = commonSchema.$defs.contentStatus;
if (contentStatus.type !== "string") {
  fail("contentStatus must have type 'string'");
}
const expectedContentStatuses = ["current", "archive", "review"];
if (
  !Array.isArray(contentStatus.enum) ||
  contentStatus.enum.length !== expectedContentStatuses.length ||
  !expectedContentStatuses.every((v) => contentStatus.enum.includes(v))
) {
  fail(`contentStatus enum must contain exactly [${expectedContentStatuses.join(", ")}]`);
}

// Verification of sourceProvenance (must not be weakened)
const sourceProvenance = commonSchema.$defs.sourceProvenance;
if (sourceProvenance.type !== "object") {
  fail("sourceProvenance must have type 'object'");
}
const expectedProvenanceRequired = [
  "sourceUrl",
  "sourceSnapshotId",
  "sourceSha256",
  "extractedAt",
  "extractorId",
  "extractorVersion",
  "verification"
];
if (
  !Array.isArray(sourceProvenance.required) ||
  sourceProvenance.required.length !== expectedProvenanceRequired.length ||
  !expectedProvenanceRequired.every((prop) => sourceProvenance.required.includes(prop))
) {
  fail(`sourceProvenance required properties must match: [${expectedProvenanceRequired.join(", ")}]`);
}
if (sourceProvenance.properties?.sourceSha256?.pattern !== "^[0-9a-fA-F]{64}$") {
  fail("sourceProvenance.sourceSha256 must require 64 hexadecimal characters via pattern");
}
if (sourceProvenance.properties?.verification?.$ref !== "#/$defs/verificationState") {
  fail("sourceProvenance.verification must reference #/$defs/verificationState");
}
if (sourceProvenance.properties?.extractedAt?.format !== "date-time") {
  fail("sourceProvenance.extractedAt must specify format 'date-time'");
}
if (sourceProvenance.additionalProperties !== false) {
  fail("sourceProvenance must specify additionalProperties: false to prevent undocumented provenance fields");
}

// Verification of baseEntity
const baseEntity = commonSchema.$defs.baseEntity;
if (baseEntity.type !== "object") {
  fail("baseEntity must have type 'object'");
}
const expectedBaseEntityRequired = [
  "id",
  "slug",
  "entityType",
  "title",
  "provenance",
  "status",
  "tags",
  "audienceIds"
];
if (
  !Array.isArray(baseEntity.required) ||
  baseEntity.required.length !== expectedBaseEntityRequired.length ||
  !expectedBaseEntityRequired.every((prop) => baseEntity.required.includes(prop))
) {
  fail(`baseEntity required properties must match: [${expectedBaseEntityRequired.join(", ")}]`);
}
if (baseEntity.properties?.provenance?.items?.$ref !== "#/$defs/sourceProvenance") {
  fail("baseEntity.provenance items must reference #/$defs/sourceProvenance");
}
if (baseEntity.properties?.status?.$ref !== "#/$defs/contentStatus") {
  fail("baseEntity.status must reference #/$defs/contentStatus");
}
if (!baseEntity.properties?.summary || !baseEntity.properties?.bodyHtml) {
  fail("baseEntity must define optional 'summary' and 'bodyHtml' properties");
}

// Verification of contentSection
const contentSection = commonSchema.$defs.contentSection;
if (contentSection.type !== "object") {
  fail("contentSection must have type 'object'");
}
if (!contentSection.required?.includes("bodyHtml")) {
  fail("contentSection must require 'bodyHtml' for lossless section copy");
}
if (contentSection.additionalProperties !== false) {
  fail("contentSection must specify additionalProperties: false");
}
if (contentSection.properties?.bodyHtml?.type !== "string" || (contentSection.properties?.bodyHtml?.minLength ?? 0) < 1) {
  fail("contentSection.bodyHtml must be a non-empty string (minLength >= 1)");
}

// Verification of sourceLink
const sourceLink = commonSchema.$defs.sourceLink;
if (sourceLink.type !== "object") {
  fail("sourceLink must have type 'object'");
}
const expectedSourceLinkRequired = ["url", "kind"];
if (
  !Array.isArray(sourceLink.required) ||
  !expectedSourceLinkRequired.every((prop) => sourceLink.required.includes(prop))
) {
  fail(`sourceLink required properties must include [${expectedSourceLinkRequired.join(", ")}]`);
}
if (sourceLink.additionalProperties !== false) {
  fail("sourceLink must specify additionalProperties: false");
}
if (sourceLink.properties?.url?.type !== "string" || (sourceLink.properties?.url?.minLength ?? 0) < 1) {
  fail("sourceLink.url must be a non-empty string (minLength >= 1)");
}
const expectedSourceLinkKinds = ["internal", "external", "document", "asset", "other"];
const sourceLinkKindEnum = sourceLink.properties?.kind?.enum;
if (
  !Array.isArray(sourceLinkKindEnum) ||
  sourceLinkKindEnum.length !== expectedSourceLinkKinds.length ||
  !expectedSourceLinkKinds.every((k) => sourceLinkKindEnum.includes(k))
) {
  fail(`sourceLink.kind enum must contain exactly [${expectedSourceLinkKinds.join(", ")}]`);
}

// Verification of contentPayload
const contentPayload = commonSchema.$defs.contentPayload;
if (contentPayload.type !== "object") {
  fail("contentPayload must have type 'object'");
}
if (!contentPayload.required?.includes("bodyHtml")) {
  fail("contentPayload must require 'bodyHtml'");
}
if (contentPayload.properties?.bodyHtml?.type !== "string" || (contentPayload.properties?.bodyHtml?.minLength ?? 0) < 1) {
  fail("contentPayload.bodyHtml must be a non-empty string");
}

// 5. Verify core entity schemas (CONTRACT-002)
const forbiddenWords = ["erpportal", "password", "credential", "login"];

for (const [relPath, expectedConfig] of Object.entries(EXPECTED_CORE_SCHEMAS)) {
  const schema = loadedSchemas.get(relPath);
  const rawText = schemaRawTexts.get(relPath) || "";

  // Prohibit auth/ERP credentials keywords
  for (const word of forbiddenWords) {
    const re = new RegExp(`\\b${word}\\b`, "i");
    if (re.test(rawText)) {
      fail(`Found forbidden word "${word}" in "${relPath}"`);
    }
  }

  // Top-level unevaluatedProperties false
  if (schema.unevaluatedProperties !== false) {
    fail(`Core schema in "${relPath}" must specify top-level "unevaluatedProperties: false"`);
  }

  // Top-level allOf
  if (!Array.isArray(schema.allOf) || schema.allOf.length < 2) {
    fail(`Core schema in "${relPath}" must define top-level allOf array with at least 2 entries`);
  }

  // Check baseEntity reference in allOf
  const baseRefEntry = schema.allOf.find(
    (entry) =>
      entry.$ref === "common.schema.json#/$defs/baseEntity" ||
      entry.$ref === "urn:bit-mesra-modernization:contracts:v1:common#/$defs/baseEntity"
  );
  if (!baseRefEntry) {
    fail(`Core schema in "${relPath}" must compose common baseEntity via allOf reference`);
  }

  // Find the entity-specific schema object
  const entityDef = schema.allOf.find((entry) => entry.type === "object" && entry.properties);
  if (!entityDef) {
    fail(`Core schema in "${relPath}" must define an object subschema with properties in allOf`);
  }

  // Must NOT put additionalProperties: false on the subschema because it rejects base properties
  if (entityDef.additionalProperties === false) {
    fail(
      `Core schema in "${relPath}" must NOT specify "additionalProperties: false" on allOf subschema (top-level unevaluatedProperties handles closure)`
    );
  }

  const props = entityDef.properties || {};
  const req = entityDef.required || [];

  // entityType const check & uniqueness
  const entityTypeConst = props.entityType?.const;
  if (entityTypeConst !== expectedConfig.entityType) {
    fail(
      `Core schema in "${relPath}" must fix entityType with const "${expectedConfig.entityType}", got "${entityTypeConst}"`
    );
  }
  if (seenEntityTypes.has(entityTypeConst)) {
    fail(`Duplicate entityType const detected: "${entityTypeConst}" in "${relPath}"`);
  }
  seenEntityTypes.add(entityTypeConst);

  // Required properties must exactly equal expected requiredProps (extra required fields fail)
  const expectedRequired = [...expectedConfig.requiredProps].sort();
  const actualRequired = [...req].sort();
  if (
    actualRequired.length !== expectedRequired.length ||
    !expectedRequired.every((prop, idx) => actualRequired[idx] === prop)
  ) {
    fail(
      `Core schema in "${relPath}" entity-specific required properties must exactly match [${expectedRequired.join(", ")}], got [${actualRequired.join(", ")}]`
    );
  }

  // Summary must NOT be required
  if (req.includes("summary")) {
    fail(`Core schema in "${relPath}" must not require optional "summary"`);
  }

  // Content-bearing vs binary document checks
  if (expectedConfig.isContentBearing) {
    // bodyHtml non-empty string
    if (props.bodyHtml?.type !== "string" || (props.bodyHtml?.minLength ?? 0) < 1) {
      fail(`Core schema in "${relPath}" must constrain bodyHtml as non-empty string (type: string, minLength >= 1)`);
    }

    // contentSections referencing common contentSection
    if (props.contentSections?.type !== "array") {
      fail(`Core schema in "${relPath}" contentSections must be an array`);
    }
    const contentSectionRef = props.contentSections?.items?.$ref;
    if (
      contentSectionRef !== "common.schema.json#/$defs/contentSection" &&
      contentSectionRef !== "urn:bit-mesra-modernization:contracts:v1:common#/$defs/contentSection"
    ) {
      fail(
        `Core schema in "${relPath}" contentSections items must reference common contentSection, got "${contentSectionRef}"`
      );
    }

    // sourceLinks referencing common sourceLink
    if (props.sourceLinks?.type !== "array") {
      fail(`Core schema in "${relPath}" sourceLinks must be an array`);
    }
    const sourceLinkRef = props.sourceLinks?.items?.$ref;
    if (
      sourceLinkRef !== "common.schema.json#/$defs/sourceLink" &&
      sourceLinkRef !== "urn:bit-mesra-modernization:contracts:v1:common#/$defs/sourceLink"
    ) {
      fail(`Core schema in "${relPath}" sourceLinks items must reference common sourceLink, got "${sourceLinkRef}"`);
    }
  } else {
    // Binary document schema: bodyHtml MUST NOT be required
    if (req.includes("bodyHtml")) {
      fail(`Binary document schema in "${relPath}" must NOT require bodyHtml`);
    }
    // Must require originalUrl only
    if (!req.includes("originalUrl")) {
      fail(`Document schema in "${relPath}" must require originalUrl`);
    }
  }

  // Relationships must be unique arrays of strings
  for (const relName of expectedConfig.relationships) {
    const relProp = props[relName];
    if (!relProp) {
      fail(`Core schema in "${relPath}" missing relationship property definition for "${relName}"`);
    }
    if (relProp.type !== "array" || relProp.items?.type !== "string" || relProp.uniqueItems !== true) {
      fail(
        `Core schema in "${relPath}" relationship "${relName}" must be an array of strings with uniqueItems: true`
      );
    }
  }
}

// 6. Check that NO body/content field has maxLength constraint
function checkNoMaxLength(node, pathStr = "") {
  if (typeof node !== "object" || node === null) return;
  const bodyFieldNames = ["bodyHtml", "contentSections", "objectivesHtml", "outcomesHtml"];
  for (const [key, val] of Object.entries(node)) {
    const currentPath = pathStr ? `${pathStr}.${key}` : key;
    if (bodyFieldNames.includes(key) && typeof val === "object" && val !== null) {
      if ("maxLength" in val) {
        fail(`Forbidden maxLength constraint found on full-copy field "${currentPath}"`);
      }
    }
    checkNoMaxLength(val, currentPath);
  }
}
for (const [relPath, schema] of loadedSchemas.entries()) {
  checkNoMaxLength(schema, relPath);
}

// 7. Bounded ref-integrity checks
function collectRefs(node, collector = []) {
  if (typeof node !== "object" || node === null) return collector;
  if (Array.isArray(node)) {
    for (const item of node) {
      collectRefs(item, collector);
    }
    return collector;
  }
  if (typeof node.$ref === "string") {
    collector.push(node.$ref);
  }
  for (const value of Object.values(node)) {
    collectRefs(value, collector);
  }
  return collector;
}

for (const [relPath, schema] of loadedSchemas.entries()) {
  const refs = collectRefs(schema);
  for (const ref of refs) {
    let targetSchema;
    let pointer;

    if (ref.startsWith("#")) {
      targetSchema = schema;
      pointer = ref.slice(1);
    } else if (ref.startsWith("common.schema.json#")) {
      targetSchema = commonSchema;
      pointer = ref.slice("common.schema.json#".length);
    } else if (ref.startsWith("urn:bit-mesra-modernization:contracts:v1:common#")) {
      targetSchema = commonSchema;
      pointer = ref.slice("urn:bit-mesra-modernization:contracts:v1:common#".length);
    } else {
      fail(`Unsupported reference format "${ref}" in "${relPath}"`);
    }

    if (!pointer.startsWith("/")) {
      fail(`Invalid pointer "${pointer}" in ref "${ref}" in "${relPath}"`);
    }

    const segments = pointer
      .slice(1)
      .split("/")
      .map((s) => s.replace(/~1/g, "/").replace(/~0/g, "~"));

    let current = targetSchema;
    for (const seg of segments) {
      if (typeof current !== "object" || current === null || !(seg in current)) {
        fail(`Unresolvable reference "${ref}" in "${relPath}" (failed at segment "${seg}")`);
      }
      current = current[seg];
    }
  }
}

// 8. Synthetic fixtures validation
const fixturesDir = path.join(packageRoot, "fixtures");
if (fs.existsSync(fixturesDir)) {
  const fixtureFiles = fs.readdirSync(fixturesDir).filter((f) => f.endsWith(".json"));
  for (const fName of fixtureFiles) {
    const fPath = path.join(fixturesDir, fName);
    let fixture;
    try {
      fixture = JSON.parse(fs.readFileSync(fPath, "utf-8"));
    } catch (err) {
      fail(`Failed to parse fixture "${fName}": ${err.message}`);
    }

    // Find corresponding core schema config
    const matchingConfig = Object.values(EXPECTED_CORE_SCHEMAS).find(
      (c) => c.entityType === fixture.entityType
    );
    if (!matchingConfig) {
      fail(`Fixture "${fName}" has unknown entityType "${fixture.entityType}"`);
    }

    // Verify baseEntity required fields
    for (const prop of expectedBaseEntityRequired) {
      if (fixture[prop] === undefined) {
        fail(`Fixture "${fName}" is missing required baseEntity property "${prop}"`);
      }
    }

    // Verify entity-specific required fields
    for (const prop of matchingConfig.requiredProps) {
      if (fixture[prop] === undefined) {
        fail(`Fixture "${fName}" is missing required entity property "${prop}"`);
      }
    }

    // Verify provenance records
    if (!Array.isArray(fixture.provenance) || fixture.provenance.length === 0) {
      fail(`Fixture "${fName}" must have non-empty provenance array`);
    }
    for (const prov of fixture.provenance) {
      for (const provProp of expectedProvenanceRequired) {
        if (!prov[provProp]) {
          fail(`Fixture "${fName}" provenance entry missing "${provProp}"`);
        }
      }
      if (!/^[0-9a-fA-F]{64}$/.test(prov.sourceSha256)) {
        fail(`Fixture "${fName}" provenance sourceSha256 must be 64 hex characters`);
      }
      if (!expectedVerificationStates.includes(prov.verification)) {
        fail(`Fixture "${fName}" provenance verification invalid: "${prov.verification}"`);
      }
    }

    // If content-bearing, verify bodyHtml
    if (matchingConfig.isContentBearing) {
      if (typeof fixture.bodyHtml !== "string" || fixture.bodyHtml.length === 0) {
        fail(`Fixture "${fName}" must have non-empty bodyHtml string`);
      }
      if (!Array.isArray(fixture.contentSections)) {
        fail(`Fixture "${fName}" must have contentSections array`);
      }
      if (!Array.isArray(fixture.sourceLinks)) {
        fail(`Fixture "${fName}" must have sourceLinks array`);
      }
    } else if (fixture.entityType === "document") {
      if (typeof fixture.originalUrl !== "string" || fixture.originalUrl.length === 0) {
        fail(`Document fixture "${fName}" must have non-empty originalUrl`);
      }
      if (!Array.isArray(fixture.relatedEntityIds)) {
        fail(`Document fixture "${fName}" must have relatedEntityIds array`);
      }
      if (!Array.isArray(fixture.sourcePageUrls)) {
        fail(`Document fixture "${fName}" must have sourcePageUrls array`);
      }
    }
  }
}

console.log(`PASS: Contracts package validation succeeded (${loadedSchemas.size} schema(s) verified).`);

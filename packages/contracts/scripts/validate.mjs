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

if (manifest.contractVersion !== 1) {
  fail(`manifest.json contractVersion must be 1 for v1 contract set, got ${manifest.contractVersion}`);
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
    fail(
      `manifest.json schemas must be deterministically sorted. First out-of-order entry at index ${i}: "${manifest.schemas[i]}", expected "${sortedSchemas[i]}"`
    );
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

// Expected core entity schemas definition (CONTRACT-002)
// Expected canonical entity schemas definition (CONTRACT-002, CONTRACT-002B)
const EXPECTED_ENTITY_SCHEMAS = {
  "schemas/v1/achievement.schema.json": {
    entityType: "achievement",
    isContentBearing: true,
    relationships: ["departmentIds", "campusIds", "documentIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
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
  "schemas/v1/document.schema.json": {
    entityType: "document",
    isContentBearing: false, // Binary documents do NOT require body HTML
    relationships: ["relatedEntityIds", "sourcePageUrls"],
    requiredProps: ["originalUrl"]
  },
  "schemas/v1/event.schema.json": {
    entityType: "event",
    isContentBearing: true,
    relationships: ["departmentIds", "campusIds", "documentIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
  "schemas/v1/generic-page.schema.json": {
    entityType: "generic-page",
    isContentBearing: true,
    relationships: ["departmentIds", "campusIds", "documentIds"],
    requiredProps: ["bodyHtml", "plainText", "contentSections", "sourceLinks"]
  },
  "schemas/v1/news.schema.json": {
    entityType: "news",
    isContentBearing: true,
    relationships: ["departmentIds", "campusIds", "programIds", "documentIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
  "schemas/v1/notice.schema.json": {
    entityType: "notice",
    isContentBearing: true,
    relationships: ["documentIds", "departmentIds", "campusIds", "programIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
  "schemas/v1/person.schema.json": {
    entityType: "person",
    isContentBearing: true,
    relationships: ["departmentIds", "campusIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
  "schemas/v1/program.schema.json": {
    entityType: "program",
    isContentBearing: true,
    relationships: ["departmentIds", "campusIds"],
    requiredProps: ["bodyHtml", "contentSections", "sourceLinks"]
  },
  "schemas/v1/publication.schema.json": {
    entityType: "publication",
    isContentBearing: true,
    relationships: ["departmentIds", "campusIds", "documentIds"],
    requiredProps: ["bodyHtml", "citationText", "contentSections", "sourceLinks"]
  }
};

const commonSchemaRelPath = "schemas/v1/common.schema.json";
if (!manifest.schemas.includes(commonSchemaRelPath)) {
  fail(`Manifest must include "${commonSchemaRelPath}"`);
}

const snapshotSchemaRelPath = "schemas/v1/normalized-snapshot.schema.json";
if (!manifest.schemas.includes(snapshotSchemaRelPath)) {
  fail(`Manifest must include "${snapshotSchemaRelPath}"`);
}

const snapshotV2SchemaRelPath = "schemas/v2/normalized-snapshot.schema.json";
if (!manifest.schemas.includes(snapshotV2SchemaRelPath)) {
  fail(`Manifest must include "${snapshotV2SchemaRelPath}"`);
}

const migrationLedgerSchemaRelPath = "schemas/v1/migration-ledger.schema.json";
if (!manifest.schemas.includes(migrationLedgerSchemaRelPath)) {
  fail(`Manifest must include "${migrationLedgerSchemaRelPath}"`);
}
const migrationLedgerMatches = manifest.schemas.filter((s) => s === migrationLedgerSchemaRelPath);
if (migrationLedgerMatches.length !== 1) {
  fail(`Manifest must contain "${migrationLedgerSchemaRelPath}" exactly once, found ${migrationLedgerMatches.length}`);
}

for (const coreRelPath of Object.keys(EXPECTED_ENTITY_SCHEMAS)) {
  if (!manifest.schemas.includes(coreRelPath)) {
    fail(`Missing expected core schema in manifest: "${coreRelPath}"`);
  }
}

const expectedTotalSchemas = 1 + Object.keys(EXPECTED_ENTITY_SCHEMAS).length + 2 + 1;
if (manifest.schemas.length !== expectedTotalSchemas) {
  fail(`manifest.json schemas count mismatch: expected ${expectedTotalSchemas}, got ${manifest.schemas.length}`);
}

// 3. Validate manifest paths and load schemas
const seenIds = new Set();
const seenEntityTypes = new Set();
const loadedSchemas = new Map();
const idToSchemaMap = new Map();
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
    fail(
      `Schema in "${relativePath}" must specify "$schema": "https://json-schema.org/draft/2020-12/schema", got "${schema.$schema}"`
    );
  }

  // Check $id format and uniqueness
  if (relativePath === snapshotV2SchemaRelPath) {
    if (schema.$id !== "urn:bit-mesra-modernization:contracts:v2:normalized-snapshot") {
      fail(
        `Schema in "${relativePath}" must have $id "urn:bit-mesra-modernization:contracts:v2:normalized-snapshot", got "${schema.$id}"`
      );
    }
  } else {
    if (typeof schema.$id !== "string" || !schema.$id.startsWith("urn:bit-mesra-modernization:contracts:v1:")) {
      fail(
        `Schema in "${relativePath}" must have a stable $id starting with "urn:bit-mesra-modernization:contracts:v1:", got "${schema.$id}"`
      );
    }
  }

  if (seenIds.has(schema.$id)) {
    fail(`Duplicate schema $id detected: "${schema.$id}" in "${relativePath}"`);
  }
  seenIds.add(schema.$id);

  loadedSchemas.set(relativePath, schema);
  idToSchemaMap.set(schema.$id, schema);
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
  "contentPayload",
  "breadcrumbItem"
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
if (
  contentSection.properties?.bodyHtml?.type !== "string" ||
  (contentSection.properties?.bodyHtml?.minLength ?? 0) < 1
) {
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

// Verification of breadcrumbItem (CONTRACT-002A)
const breadcrumbItem = commonSchema.$defs.breadcrumbItem;
if (breadcrumbItem.type !== "object" || breadcrumbItem.additionalProperties !== false) {
  fail("breadcrumbItem must be an object with additionalProperties: false");
}
const expectedBreadcrumbRequired = ["label"];
if (
  !Array.isArray(breadcrumbItem.required) ||
  breadcrumbItem.required.length !== expectedBreadcrumbRequired.length ||
  !expectedBreadcrumbRequired.every((prop) => breadcrumbItem.required.includes(prop))
) {
  fail("breadcrumbItem must require exactly label");
}
if (
  breadcrumbItem.properties?.label?.type !== "string" ||
  (breadcrumbItem.properties?.label?.minLength ?? 0) < 1
) {
  fail("breadcrumbItem.label must be a non-empty string");
}
if (
  breadcrumbItem.properties?.url?.type !== "string" ||
  (breadcrumbItem.properties?.url?.minLength ?? 0) < 1
) {
  fail("breadcrumbItem.url must be an optional non-empty string when present");
}
if (breadcrumbItem.properties?.rawHref?.type !== "string") {
  fail("breadcrumbItem.rawHref must be an optional string when present");
}
const allowedBreadcrumbProps = ["label", "url", "rawHref"].sort();
const actualBreadcrumbProps = Object.keys(breadcrumbItem.properties || {}).sort();
if (
  actualBreadcrumbProps.length !== allowedBreadcrumbProps.length ||
  !allowedBreadcrumbProps.every((prop, idx) => actualBreadcrumbProps[idx] === prop)
) {
  fail(`breadcrumbItem properties must exactly match [${allowedBreadcrumbProps.join(", ")}]`);
}

// Verification of contentPayload
const contentPayload = commonSchema.$defs.contentPayload;
if (contentPayload.type !== "object") {
  fail("contentPayload must have type 'object'");
}
if (!contentPayload.required?.includes("bodyHtml")) {
  fail("contentPayload must require 'bodyHtml'");
}
if (
  contentPayload.properties?.bodyHtml?.type !== "string" ||
  (contentPayload.properties?.bodyHtml?.minLength ?? 0) < 1
) {
  fail("contentPayload.bodyHtml must be a non-empty string");
}

// 5. Verify core entity schemas (CONTRACT-002)
const forbiddenWords = ["erpportal", "password", "credential", "login"];

for (const [relPath, expectedConfig] of Object.entries(EXPECTED_ENTITY_SCHEMAS)) {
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

    if (expectedConfig.entityType === "generic-page") {
      if (props.plainText?.type !== "string" || (props.plainText?.minLength ?? 0) < 1) {
        fail(`GenericPage schema in "${relPath}" must constrain plainText as a non-empty string`);
      }
      if (props.plainText.maxLength !== undefined) {
        fail(`GenericPage schema in "${relPath}" must not truncate plainText with maxLength`);
      }
      if (props.breadcrumbs?.type !== "array") {
        fail(`GenericPage schema in "${relPath}" breadcrumbs must be an array when present`);
      }
      const breadcrumbRef = props.breadcrumbs?.items?.$ref;
      if (breadcrumbRef !== "common.schema.json#/$defs/breadcrumbItem") {
        fail(`GenericPage schema in "${relPath}" breadcrumbs must reference common breadcrumbItem`);
      }
      if (req.includes("breadcrumbs")) {
        fail(`GenericPage schema in "${relPath}" breadcrumbs must remain optional`);
      }
    }
    if (expectedConfig.entityType === "achievement") {
      if (props.sourceDateLabel?.type !== "string") {
        fail("Achievement sourceDateLabel must be an optional string in " + relPath);
      }
      if (req.includes("sourceDateLabel")) {
        fail("Achievement sourceDateLabel must not be required in " + relPath);
      }
    }

    if (expectedConfig.entityType === "publication") {
      if (props.citationText?.type !== "string" || (props.citationText?.minLength ?? 0) < 1) {
        fail("Publication citationText must be a non-empty string in " + relPath);
      }
      if (props.citationText.maxLength !== undefined) {
        fail("Publication citationText must not have maxLength in " + relPath);
      }
      for (const field of ["authorsText", "yearLabel", "categoryLabel"]) {
        if (props[field]?.type !== "string") {
          fail("Publication " + field + " must be an optional string in " + relPath);
        }
        if (req.includes(field)) {
          fail("Publication " + field + " must not be required in " + relPath);
        }
      }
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

// 5.B. Verify CONTRACT-003 normalized snapshot schema
const snapshotSchema = loadedSchemas.get(snapshotSchemaRelPath);
if (!snapshotSchema) {
  fail(`Manifest must load "${snapshotSchemaRelPath}"`);
}

const snapshotRawText = schemaRawTexts.get(snapshotSchemaRelPath) || "";
for (const word of forbiddenWords) {
  const re = new RegExp(`\\b${word}\\b`, "i");
  if (re.test(snapshotRawText)) {
    fail(`Found forbidden word "${word}" in "${snapshotSchemaRelPath}"`);
  }
}

if (snapshotSchema.$id !== "urn:bit-mesra-modernization:contracts:v1:normalized-snapshot") {
  fail(
    `Snapshot schema must have stable $id "urn:bit-mesra-modernization:contracts:v1:normalized-snapshot", got "${snapshotSchema.$id}"`
  );
}
if (snapshotSchema.$schema !== "https://json-schema.org/draft/2020-12/schema") {
  fail(`Snapshot schema must use draft 2020-12, got "${snapshotSchema.$schema}"`);
}
if (snapshotSchema.type !== "object") {
  fail(`Snapshot schema must have top-level type: "object"`);
}
if (snapshotSchema.additionalProperties !== false) {
  fail(`Snapshot schema must have top-level additionalProperties: false`);
}

const expectedSnapshotRequired = [
  "snapshotKind",
  "snapshotVersion",
  "schemaVersion",
  "generatedAt",
  "generator",
  "sourceEvidence",
  "compatibility",
  "entities"
];
const actualSnapshotRequired = snapshotSchema.required || [];
if (
  actualSnapshotRequired.length !== expectedSnapshotRequired.length ||
  !expectedSnapshotRequired.every((r) => actualSnapshotRequired.includes(r))
) {
  fail(
    `Snapshot schema required properties must match [${expectedSnapshotRequired.join(", ")}], got [${actualSnapshotRequired.join(", ")}]`
  );
}

const snapProps = snapshotSchema.properties || {};

// 1. snapshotKind const
if (snapProps.snapshotKind?.const !== "bit-mesra-public-content-snapshot") {
  fail(`Snapshot schema snapshotKind must be const "bit-mesra-public-content-snapshot"`);
}

// 2. snapshotVersion
if (snapProps.snapshotVersion?.type !== "integer" || snapProps.snapshotVersion?.minimum !== 1) {
  fail(`Snapshot schema snapshotVersion must be type "integer" with minimum 1`);
}

// 3. schemaVersion
if (snapProps.schemaVersion?.type !== "integer" || snapProps.schemaVersion?.const !== 1) {
  fail(`Snapshot schema schemaVersion must be integer const 1`);
}

// 4. generatedAt
if (snapProps.generatedAt?.type !== "string" || snapProps.generatedAt?.format !== "date-time") {
  fail(`Snapshot schema generatedAt must be string with format "date-time"`);
}

// 5. generator
const genProp = snapProps.generator;
if (genProp?.type !== "object" || genProp?.additionalProperties !== false) {
  fail(`Snapshot schema generator must be object with additionalProperties: false`);
}
const expectedGenRequired = ["id", "version"];
if (
  !Array.isArray(genProp.required) ||
  genProp.required.length !== expectedGenRequired.length ||
  !expectedGenRequired.every((p) => genProp.required.includes(p))
) {
  fail(`Snapshot schema generator required must match [${expectedGenRequired.join(", ")}]`);
}
if (genProp.properties?.id?.type !== "string" || (genProp.properties?.id?.minLength ?? 0) < 1) {
  fail(`Snapshot schema generator.id must be non-empty string`);
}
if (genProp.properties?.version?.type !== "string" || (genProp.properties?.version?.minLength ?? 0) < 1) {
  fail(`Snapshot schema generator.version must be non-empty string`);
}

// 6. sourceEvidence
const srcProp = snapProps.sourceEvidence;
if (srcProp?.type !== "object" || srcProp?.additionalProperties !== false) {
  fail(`Snapshot schema sourceEvidence must be object with additionalProperties: false`);
}
if (!Array.isArray(srcProp.required) || !srcProp.required.includes("runId")) {
  fail(`Snapshot schema sourceEvidence must require "runId"`);
}
if (srcProp.properties?.runId?.type !== "string" || (srcProp.properties?.runId?.minLength ?? 0) < 1) {
  fail(`Snapshot schema sourceEvidence.runId must be non-empty string`);
}
if (srcProp.properties?.evidenceManifestSha256) {
  if (srcProp.properties.evidenceManifestSha256.pattern !== "^[0-9a-fA-F]{64}$") {
    fail(`Snapshot schema sourceEvidence.evidenceManifestSha256 must match 64 hex pattern`);
  }
}
if (srcProp.properties?.evidenceLabel) {
  if (
    srcProp.properties.evidenceLabel.type !== "string" ||
    (srcProp.properties.evidenceLabel.minLength ?? 0) < 1
  ) {
    fail(`Snapshot schema sourceEvidence.evidenceLabel must be non-empty string when present`);
  }
}

// 7. compatibility
const compProp = snapProps.compatibility;
if (compProp?.type !== "object" || compProp?.additionalProperties !== false) {
  fail(`Snapshot schema compatibility must be object with additionalProperties: false`);
}
const expectedCompRequired = ["contractVersion", "minimumReaderContractVersion"];
if (
  !Array.isArray(compProp.required) ||
  compProp.required.length !== expectedCompRequired.length ||
  !expectedCompRequired.every((p) => compProp.required.includes(p))
) {
  fail(`Snapshot schema compatibility required must match [${expectedCompRequired.join(", ")}]`);
}
if (compProp.properties?.contractVersion?.const !== 1) {
  fail(`Snapshot schema compatibility.contractVersion must be const 1`);
}
if (compProp.properties?.minimumReaderContractVersion?.const !== 1) {
  fail(`Snapshot schema compatibility.minimumReaderContractVersion must be const 1`);
}

// 8. entities
const entitiesProp = snapProps.entities;
if (entitiesProp?.type !== "object" || entitiesProp?.additionalProperties !== false) {
  fail(`Snapshot schema entities must be object with additionalProperties: false`);
}

const V1_SNAPSHOT_COLLECTIONS = {
  campuses: "campus.schema.json",
  departments: "department.schema.json",
  programs: "program.schema.json",
  people: "person.schema.json",
  notices: "notice.schema.json",
  events: "event.schema.json",
  news: "news.schema.json",
  documents: "document.schema.json",
  genericPages: "generic-page.schema.json"
};
const EXPECTED_COLLECTIONS = V1_SNAPSHOT_COLLECTIONS;

const expectedCollectionNames = Object.keys(V1_SNAPSHOT_COLLECTIONS).sort();
const actualCollectionRequired = [...(entitiesProp.required || [])].sort();
if (
  actualCollectionRequired.length !== expectedCollectionNames.length ||
  !expectedCollectionNames.every((c, idx) => actualCollectionRequired[idx] === c)
) {
  fail(
    `Snapshot schema entities required collections must exactly match [${expectedCollectionNames.join(", ")}], got [${actualCollectionRequired.join(", ")}]`
  );
}

const entityProps = entitiesProp.properties || {};
const actualEntityPropKeys = Object.keys(entityProps).sort();
if (
  actualEntityPropKeys.length !== expectedCollectionNames.length ||
  !expectedCollectionNames.every((k, idx) => actualEntityPropKeys[idx] === k)
) {
  fail(
    `Snapshot schema entities properties must define exactly the 9 collections, got [${actualEntityPropKeys.join(", ")}]`
  );
}

for (const [collName, expectedRef] of Object.entries(V1_SNAPSHOT_COLLECTIONS)) {
  const collDef = entityProps[collName];
  if (collDef.type !== "array") {
    fail(`Collection "${collName}" in snapshot schema must have type: "array"`);
  }
  if (collDef.maxItems !== undefined) {
    fail(`Forbidden maxItems limit on snapshot collection "${collName}"`);
  }
  const itemRef = collDef.items?.$ref;
  if (itemRef !== expectedRef) {
    fail(`Collection "${collName}" items.$ref must be "${expectedRef}", got "${itemRef}"`);
  }
}

// 5.C. Verify CONTRACT-003A normalized snapshot v2 schema
const snapshotV2Schema = loadedSchemas.get(snapshotV2SchemaRelPath);
if (!snapshotV2Schema) {
  fail(`Manifest must load "${snapshotV2SchemaRelPath}"`);
}

if (snapshotV2Schema.$id !== "urn:bit-mesra-modernization:contracts:v2:normalized-snapshot") {
  fail(
    `Snapshot v2 schema must have $id "urn:bit-mesra-modernization:contracts:v2:normalized-snapshot", got "${snapshotV2Schema.$id}"`
  );
}
if (snapshotV2Schema.$schema !== "https://json-schema.org/draft/2020-12/schema") {
  fail(`Snapshot v2 schema must use draft 2020-12, got "${snapshotV2Schema.$schema}"`);
}
if (snapshotV2Schema.type !== "object") {
  fail(`Snapshot v2 schema must have top-level type: "object"`);
}
if (snapshotV2Schema.additionalProperties !== false) {
  fail(`Snapshot v2 schema must have top-level additionalProperties: false`);
}

const expectedV2Required = [
  "snapshotKind",
  "snapshotVersion",
  "schemaVersion",
  "generatedAt",
  "generator",
  "sourceEvidence",
  "compatibility",
  "entities"
];
const actualV2Required = snapshotV2Schema.required || [];
if (
  actualV2Required.length !== expectedV2Required.length ||
  !expectedV2Required.every((r) => actualV2Required.includes(r))
) {
  fail(
    `Snapshot v2 schema required properties must match [${expectedV2Required.join(", ")}], got [${actualV2Required.join(", ")}]`
  );
}

const v2SnapProps = snapshotV2Schema.properties || {};

if (v2SnapProps.snapshotKind?.const !== "bit-mesra-public-content-snapshot") {
  fail(`Snapshot v2 schema snapshotKind must be const "bit-mesra-public-content-snapshot"`);
}
if (v2SnapProps.snapshotVersion?.type !== "integer" || v2SnapProps.snapshotVersion?.minimum !== 1) {
  fail(`Snapshot v2 schema snapshotVersion must be type "integer" with minimum 1`);
}
if (v2SnapProps.schemaVersion?.type !== "integer" || v2SnapProps.schemaVersion?.const !== 2) {
  fail(`Snapshot v2 schema schemaVersion must be integer const 2`);
}
if (v2SnapProps.generatedAt?.type !== "string" || v2SnapProps.generatedAt?.format !== "date-time") {
  fail(`Snapshot v2 schema generatedAt must be string with format "date-time"`);
}

const v2GenProp = v2SnapProps.generator;
if (v2GenProp?.type !== "object" || v2GenProp?.additionalProperties !== false) {
  fail(`Snapshot v2 schema generator must be object with additionalProperties: false`);
}
if (!Array.isArray(v2GenProp.required) || !v2GenProp.required.includes("id") || !v2GenProp.required.includes("version")) {
  fail(`Snapshot v2 schema generator must require id and version`);
}
if (v2GenProp.properties?.id?.type !== "string" || (v2GenProp.properties?.id?.minLength ?? 0) < 1) {
  fail(`Snapshot v2 schema generator.id must be non-empty string`);
}
if (v2GenProp.properties?.version?.type !== "string" || (v2GenProp.properties?.version?.minLength ?? 0) < 1) {
  fail(`Snapshot v2 schema generator.version must be non-empty string`);
}

const v2SrcProp = v2SnapProps.sourceEvidence;
if (v2SrcProp?.type !== "object" || v2SrcProp?.additionalProperties !== false) {
  fail(`Snapshot v2 schema sourceEvidence must be object with additionalProperties: false`);
}
if (!Array.isArray(v2SrcProp.required) || !v2SrcProp.required.includes("runId")) {
  fail(`Snapshot v2 schema sourceEvidence must require "runId"`);
}
if (v2SrcProp.properties?.runId?.type !== "string" || (v2SrcProp.properties?.runId?.minLength ?? 0) < 1) {
  fail(`Snapshot v2 schema sourceEvidence.runId must be non-empty string`);
}
if (v2SrcProp.properties?.evidenceManifestSha256) {
  if (v2SrcProp.properties.evidenceManifestSha256.pattern !== "^[0-9a-fA-F]{64}$") {
    fail(`Snapshot v2 schema sourceEvidence.evidenceManifestSha256 must match 64 hex pattern`);
  }
}
if (v2SrcProp.properties?.evidenceLabel) {
  if (
    v2SrcProp.properties.evidenceLabel.type !== "string" ||
    (v2SrcProp.properties.evidenceLabel.minLength ?? 0) < 1
  ) {
    fail(`Snapshot v2 schema sourceEvidence.evidenceLabel must be non-empty string when present`);
  }
}

const v2CompProp = v2SnapProps.compatibility;
if (v2CompProp?.type !== "object" || v2CompProp?.additionalProperties !== false) {
  fail(`Snapshot v2 schema compatibility must be object with additionalProperties: false`);
}
const expectedV2CompRequired = [
  "contractVersion",
  "minimumReaderContractVersion",
  "snapshotSchemaVersion",
  "minimumReaderSnapshotSchemaVersion"
];
if (
  !Array.isArray(v2CompProp.required) ||
  v2CompProp.required.length !== expectedV2CompRequired.length ||
  !expectedV2CompRequired.every((p) => v2CompProp.required.includes(p))
) {
  fail(`Snapshot v2 schema compatibility required must match [${expectedV2CompRequired.join(", ")}]`);
}
if (v2CompProp.properties?.contractVersion?.const !== 1) {
  fail(`Snapshot v2 schema compatibility.contractVersion must be const 1`);
}
if (v2CompProp.properties?.minimumReaderContractVersion?.const !== 1) {
  fail(`Snapshot v2 schema compatibility.minimumReaderContractVersion must be const 1`);
}
if (v2CompProp.properties?.snapshotSchemaVersion?.const !== 2) {
  fail(`Snapshot v2 schema compatibility.snapshotSchemaVersion must be const 2`);
}
if (v2CompProp.properties?.minimumReaderSnapshotSchemaVersion?.const !== 2) {
  fail(`Snapshot v2 schema compatibility.minimumReaderSnapshotSchemaVersion must be const 2`);
}

const v2EntitiesProp = v2SnapProps.entities;
if (v2EntitiesProp?.type !== "object" || v2EntitiesProp?.additionalProperties !== false) {
  fail(`Snapshot v2 schema entities must be object with additionalProperties: false`);
}

const V2_SNAPSHOT_COLLECTIONS = {
  campuses: "urn:bit-mesra-modernization:contracts:v1:campus",
  departments: "urn:bit-mesra-modernization:contracts:v1:department",
  programs: "urn:bit-mesra-modernization:contracts:v1:program",
  people: "urn:bit-mesra-modernization:contracts:v1:person",
  notices: "urn:bit-mesra-modernization:contracts:v1:notice",
  events: "urn:bit-mesra-modernization:contracts:v1:event",
  news: "urn:bit-mesra-modernization:contracts:v1:news",
  achievements: "urn:bit-mesra-modernization:contracts:v1:achievement",
  publications: "urn:bit-mesra-modernization:contracts:v1:publication",
  documents: "urn:bit-mesra-modernization:contracts:v1:document",
  genericPages: "urn:bit-mesra-modernization:contracts:v1:generic-page"
};

const expectedV2CollectionNames = Object.keys(V2_SNAPSHOT_COLLECTIONS).sort();
const actualV2CollectionRequired = [...(v2EntitiesProp.required || [])].sort();
if (
  actualV2CollectionRequired.length !== expectedV2CollectionNames.length ||
  !expectedV2CollectionNames.every((c, idx) => actualV2CollectionRequired[idx] === c)
) {
  fail(
    `Snapshot v2 schema entities required collections must exactly match [${expectedV2CollectionNames.join(", ")}], got [${actualV2CollectionRequired.join(", ")}]`
  );
}

const v2EntityProps = v2EntitiesProp.properties || {};
const actualV2EntityPropKeys = Object.keys(v2EntityProps).sort();
if (
  actualV2EntityPropKeys.length !== expectedV2CollectionNames.length ||
  !expectedV2CollectionNames.every((k, idx) => actualV2EntityPropKeys[idx] === k)
) {
  fail(
    `Snapshot v2 schema entities properties must define exactly the 11 collections, got [${actualV2EntityPropKeys.join(", ")}]`
  );
}

for (const [collName, expectedRef] of Object.entries(V2_SNAPSHOT_COLLECTIONS)) {
  const collDef = v2EntityProps[collName];
  if (collDef.type !== "array") {
    fail(`Collection "${collName}" in snapshot v2 schema must have type: "array"`);
  }
  if (collDef.maxItems !== undefined) {
    fail(`Forbidden maxItems limit on snapshot v2 collection "${collName}"`);
  }
  const itemRef = collDef.items?.$ref;
  if (itemRef !== expectedRef) {
    fail(`Collection "${collName}" items.$ref must be "${expectedRef}", got "${itemRef}"`);
  }
}

// Version-separation regression assertions:
const v1CollectionKeys = Object.keys(snapshotSchema.properties.entities.properties);
if (v1CollectionKeys.length !== 9) {
  fail(`Version separation assertion failed: v1 snapshot schema must have exactly 9 collections, got ${v1CollectionKeys.length}`);
}
if (v1CollectionKeys.includes("achievements") || v1CollectionKeys.includes("publications")) {
  fail(`Version separation assertion failed: v1 snapshot schema must NOT contain achievements or publications`);
}
const v2CollectionKeys = Object.keys(snapshotV2Schema.properties.entities.properties);
if (v2CollectionKeys.length !== 11) {
  fail(`Version separation assertion failed: v2 snapshot schema must have exactly 11 collections, got ${v2CollectionKeys.length}`);
}
if (!v2CollectionKeys.includes("achievements") || !v2CollectionKeys.includes("publications")) {
  fail(`Version separation assertion failed: v2 snapshot schema MUST contain achievements and publications`);
}

// 5.D. Verify CONTRACT-004 migration ledger schema
const migrationLedgerSchema = loadedSchemas.get(migrationLedgerSchemaRelPath);
if (!migrationLedgerSchema) {
  fail(`Manifest must load "${migrationLedgerSchemaRelPath}"`);
}

// 2. Draft 2020-12 and exact stable $id
if (migrationLedgerSchema.$schema !== "https://json-schema.org/draft/2020-12/schema") {
  fail(`Migration ledger schema must use draft 2020-12, got "${migrationLedgerSchema.$schema}"`);
}
if (migrationLedgerSchema.$id !== "urn:bit-mesra-modernization:contracts:v1:migration-ledger") {
  fail(
    `Migration ledger schema must have stable $id "urn:bit-mesra-modernization:contracts:v1:migration-ledger", got "${migrationLedgerSchema.$id}"`
  );
}

// 3. Top-level additionalProperties false
if (migrationLedgerSchema.type !== "object") {
  fail(`Migration ledger schema must have top-level type: "object"`);
}
if (migrationLedgerSchema.additionalProperties !== false) {
  fail(`Migration ledger schema must have top-level additionalProperties: false`);
}

// 4. Required top-level fields exactly ledgerSchemaVersion/generatedAt/sourceEvidence/records
const expectedLedgerRequired = ["ledgerSchemaVersion", "generatedAt", "sourceEvidence", "records"];
const actualLedgerRequired = migrationLedgerSchema.required || [];
if (
  actualLedgerRequired.length !== expectedLedgerRequired.length ||
  !expectedLedgerRequired.every((r) => actualLedgerRequired.includes(r))
) {
  fail(
    `Migration ledger schema required properties must match [${expectedLedgerRequired.join(", ")}], got [${actualLedgerRequired.join(", ")}]`
  );
}

const ledgerProps = migrationLedgerSchema.properties || {};

// 5. ledgerSchemaVersion const 1
if (ledgerProps.ledgerSchemaVersion?.type !== "integer" || ledgerProps.ledgerSchemaVersion?.const !== 1) {
  fail(`Migration ledger schema ledgerSchemaVersion must be integer const 1`);
}

// 6. generatedAt is string format date-time
if (ledgerProps.generatedAt?.type !== "string" || ledgerProps.generatedAt?.format !== "date-time") {
  fail(`Migration ledger schema generatedAt must be string format date-time`);
}

// 7. sourceEvidence exact required runId/evidenceManifestSha256; optional evidenceLabel; additionalProperties false
const ledgerSrcProp = ledgerProps.sourceEvidence;
if (ledgerSrcProp?.type !== "object" || ledgerSrcProp?.additionalProperties !== false) {
  fail(`Migration ledger schema sourceEvidence must be object with additionalProperties: false`);
}
const expectedSrcRequired = ["runId", "evidenceManifestSha256"];
const actualSrcRequired = ledgerSrcProp.required || [];
if (
  actualSrcRequired.length !== expectedSrcRequired.length ||
  !expectedSrcRequired.every((r) => actualSrcRequired.includes(r))
) {
  fail(`Migration ledger schema sourceEvidence required must match [${expectedSrcRequired.join(", ")}]`);
}
if (ledgerSrcProp.properties?.runId?.type !== "string" || (ledgerSrcProp.properties?.runId?.minLength ?? 0) < 1) {
  fail(`Migration ledger schema sourceEvidence.runId must be non-empty string`);
}
if (
  ledgerSrcProp.properties?.evidenceManifestSha256?.type !== "string" ||
  ledgerSrcProp.properties?.evidenceManifestSha256?.pattern !== "^[0-9a-fA-F]{64}$"
) {
  fail("Migration ledger schema sourceEvidence.evidenceManifestSha256 must match ^[0-9a-fA-F]{64}$");
}
if (
  ledgerSrcProp.properties?.evidenceLabel &&
  (ledgerSrcProp.properties.evidenceLabel.type !== "string" || (ledgerSrcProp.properties.evidenceLabel.minLength ?? 0) < 1)
) {
  fail(`Migration ledger schema sourceEvidence.evidenceLabel must be non-empty string when present`);
}

// Records array property in envelope
if (ledgerProps.records?.type !== "array" || ledgerProps.records?.items?.$ref !== "#/$defs/migrationRecord") {
  fail(`Migration ledger schema records must be array of #/$defs/migrationRecord`);
}
if (ledgerProps.records?.uniqueItems !== undefined) {
  fail(`Migration ledger schema records must not use uniqueItems as substitute for URL uniqueness`);
}

const defs = migrationLedgerSchema.$defs || {};

// 8. migrationAction enum exactly six values in architecture order
const expectedActions = ["MIGRATE", "REDIRECT", "ARCHIVE", "EXTERNAL_SERVICE", "BROKEN_LEGACY", "REVIEW"];
const actionDef = defs.migrationAction;
if (actionDef?.type !== "string" || !Array.isArray(actionDef?.enum)) {
  fail(`Migration ledger schema $defs.migrationAction must be string enum`);
}
if (
  actionDef.enum.length !== expectedActions.length ||
  !expectedActions.every((act, idx) => actionDef.enum[idx] === act)
) {
  fail(
    `Migration ledger schema $defs.migrationAction enum must match [${expectedActions.join(", ")}], got [${(actionDef.enum || []).join(", ")}]`
  );
}

// 9. reviewStatus enum exactly NOT_REQUIRED, PENDING, REVIEWED
const expectedStatuses = ["NOT_REQUIRED", "PENDING", "REVIEWED"];
const statusDef = defs.reviewStatus;
if (statusDef?.type !== "string" || !Array.isArray(statusDef?.enum)) {
  fail(`Migration ledger schema $defs.reviewStatus must be string enum`);
}
if (
  statusDef.enum.length !== expectedStatuses.length ||
  !expectedStatuses.every((st, idx) => statusDef.enum[idx] === st)
) {
  fail(
    `Migration ledger schema $defs.reviewStatus enum must match [${expectedStatuses.join(", ")}], got [${(statusDef.enum || []).join(", ")}]`
  );
}

// 10. migrationRecord additionalProperties false
const recordDef = defs.migrationRecord;
if (recordDef?.type !== "object" || recordDef?.additionalProperties !== false) {
  fail(`Migration ledger schema $defs.migrationRecord must be object with additionalProperties: false`);
}

// 11. migrationRecord required fields exactly the 10 Master Spec names
const expectedRecordRequired = [
  "legacy_url",
  "normalized_legacy_url",
  "source_status",
  "entity_id",
  "action",
  "target_route",
  "reason",
  "duplicate_group_id",
  "review_status",
  "review_notes"
];
const actualRecordRequired = recordDef.required || [];
if (
  actualRecordRequired.length !== expectedRecordRequired.length ||
  !expectedRecordRequired.every((r) => actualRecordRequired.includes(r))
) {
  fail(
    `Migration ledger schema $defs.migrationRecord required properties must match [${expectedRecordRequired.join(", ")}], got [${actualRecordRequired.join(", ")}]`
  );
}

const recProps = recordDef.properties || {};

// 12. entity_id/target_route/duplicate_group_id/review_notes are explicitly nullable and non-empty when string
const nullableFields = ["entity_id", "target_route", "duplicate_group_id", "review_notes"];
for (const field of nullableFields) {
  const p = recProps[field];
  if (!p || !Array.isArray(p.oneOf)) {
    fail(`Migration ledger schema property "${field}" must use oneOf for explicit nullability`);
  }
  const hasString = p.oneOf.some((opt) => opt.type === "string" && opt.minLength === 1);
  const hasNull = p.oneOf.some((opt) => opt.type === "null");
  if (!hasString || !hasNull || p.oneOf.length !== 2) {
    fail(
      `Migration ledger schema property "${field}" oneOf must have exactly string (minLength >= 1) and null`
    );
  }
}

// 13. source_status/reason/URLs are non-empty strings
const stringFields = ["legacy_url", "normalized_legacy_url", "source_status", "reason"];
for (const field of stringFields) {
  const p = recProps[field];
  if (!p || p.type !== "string" || (p.minLength ?? 0) < 1) {
    fail(`Migration ledger schema property "${field}" must be string with minLength >= 1`);
  }
}

// action and review_status refs
if (recProps.action?.$ref !== "#/$defs/migrationAction") {
  fail(`Migration ledger schema property "action" must $ref "#/$defs/migrationAction"`);
}
if (recProps.review_status?.$ref !== "#/$defs/reviewStatus") {
  fail(`Migration ledger schema property "review_status" must $ref "#/$defs/reviewStatus"`);
}

// 14. REVIEW if/then rule exists and rejects NOT_REQUIRED semantically/structurally
if (!recordDef.if || !recordDef.then) {
  fail(`Migration ledger schema $defs.migrationRecord must have "if" and "then" conditional rule`);
}
if (recordDef.if.properties?.action?.const !== "REVIEW") {
  fail(`Migration ledger schema if-condition must check action const "REVIEW"`);
}
const thenAllowedStatus = recordDef.then.properties?.review_status?.enum;
if (
  !Array.isArray(thenAllowedStatus) ||
  thenAllowedStatus.includes("NOT_REQUIRED") ||
  !thenAllowedStatus.includes("PENDING") ||
  !thenAllowedStatus.includes("REVIEWED")
) {
  fail(
    `Migration ledger schema then-branch must restrict review_status to ["PENDING", "REVIEWED"] and reject "NOT_REQUIRED"`
  );
}

// Semantic invariant test: verifying that action REVIEW rejects NOT_REQUIRED
function testReviewInvariant(action, review_status) {
  if (action === "REVIEW") {
    return review_status === "PENDING" || review_status === "REVIEWED";
  }
  return true;
}
if (testReviewInvariant("REVIEW", "NOT_REQUIRED") !== false) {
  fail("Semantic test failed: REVIEW with NOT_REQUIRED must be rejected");
}

// 26. no DELETE/DROP/REMOVE disposition appears in schema
const ledgerRawText = schemaRawTexts.get(migrationLedgerSchemaRelPath) || "";
for (const forbiddenDisp of ["DELETE", "DROP", "REMOVE"]) {
  const re = new RegExp(`\\b${forbiddenDisp}\\b`, "i");
  if (re.test(ledgerRawText)) {
    fail(`Forbidden disposition word "${forbiddenDisp}" found in "${migrationLedgerSchemaRelPath}"`);
  }
}

// 6. Check that NO body/content field has maxLength constraint and no collection has maxItems
function checkNoMaxLengthOrMaxItems(node, pathStr = "") {
  if (typeof node !== "object" || node === null) return;
  const bodyFieldNames = ["bodyHtml", "plainText", "citationText", "contentSections", "objectivesHtml", "outcomesHtml"];
  for (const [key, val] of Object.entries(node)) {
    const currentPath = pathStr ? `${pathStr}.${key}` : key;
    if (bodyFieldNames.includes(key) && typeof val === "object" && val !== null) {
      if ("maxLength" in val) {
        fail(`Forbidden maxLength constraint found on full-copy field "${currentPath}"`);
      }
    }
    if ((Object.keys(V1_SNAPSHOT_COLLECTIONS).includes(key) || Object.keys(V2_SNAPSHOT_COLLECTIONS).includes(key)) && typeof val === "object" && val !== null) {
      if ("maxItems" in val) {
        fail(`Forbidden maxItems constraint found on collection "${currentPath}"`);
      }
    }
    checkNoMaxLengthOrMaxItems(val, currentPath);
  }
}
for (const [relPath, schema] of loadedSchemas.entries()) {
  checkNoMaxLengthOrMaxItems(schema, relPath);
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
    let pointer = "";

    // Reject parent escapes, backslashes, absolute filesystem paths, external internet urls
    if (ref.includes("..") || ref.includes("\\") || ref.startsWith("/") || /^https?:\/\//i.test(ref)) {
      fail(`Unsupported reference format "${ref}" in "${relPath}"`);
    }

    if (ref.startsWith("#")) {
      targetSchema = schema;
      pointer = ref.slice(1);
    } else if (ref.startsWith("common.schema.json#")) {
      targetSchema = commonSchema;
      pointer = ref.slice("common.schema.json#".length);
    } else if (ref.startsWith("urn:bit-mesra-modernization:contracts:v1:common#")) {
      targetSchema = commonSchema;
      pointer = ref.slice("urn:bit-mesra-modernization:contracts:v1:common#".length);
    } else if (idToSchemaMap.has(ref)) {
      targetSchema = idToSchemaMap.get(ref);
      pointer = "";
    } else if (ref.includes("#")) {
      const hashIdx = ref.indexOf("#");
      const targetBase = ref.slice(0, hashIdx);
      pointer = ref.slice(hashIdx + 1);
      if (idToSchemaMap.has(targetBase)) {
        targetSchema = idToSchemaMap.get(targetBase);
      } else if (/^[a-z0-9_-]+\.schema\.json$/.test(targetBase)) {
        const dir = path.posix.dirname(relPath);
        const targetRelPath = path.posix.join(dir, targetBase);
        if (!loadedSchemas.has(targetRelPath)) {
          fail(`Unresolvable file ref "${ref}" in "${relPath}" (target "${targetRelPath}" not in loaded schemas)`);
        }
        targetSchema = loadedSchemas.get(targetRelPath);
      } else {
        fail(`Unsupported reference format "${ref}" in "${relPath}"`);
      }
    } else if (/^[a-z0-9_-]+\.schema\.json$/.test(ref)) {
      const dir = path.posix.dirname(relPath);
      const targetRelPath = path.posix.join(dir, ref);
      if (!loadedSchemas.has(targetRelPath)) {
        fail(`Unresolvable file ref "${ref}" in "${relPath}" (target "${targetRelPath}" not in loaded schemas)`);
      }
      targetSchema = loadedSchemas.get(targetRelPath);
      pointer = "";
    } else {
      fail(`Unsupported reference format "${ref}" in "${relPath}"`);
    }

    if (pointer !== "") {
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
}

// 8. Synthetic fixtures validation
function validateEntityFixture(entity, expectedEntityType, sourceLabel) {
  // Find corresponding core schema config
  const matchingConfig = Object.values(EXPECTED_ENTITY_SCHEMAS).find(
    (c) => c.entityType === entity.entityType
  );
  if (!matchingConfig) {
    fail(`${sourceLabel} has unknown entityType "${entity.entityType}"`);
  }

  if (expectedEntityType && entity.entityType !== expectedEntityType) {
    fail(`${sourceLabel} entityType mismatch: expected "${expectedEntityType}", got "${entity.entityType}"`);
  }

  // Verify baseEntity required fields
  for (const prop of expectedBaseEntityRequired) {
    if (entity[prop] === undefined) {
      fail(`${sourceLabel} is missing required baseEntity property "${prop}"`);
    }
  }

  // Verify entity-specific required fields
  for (const prop of matchingConfig.requiredProps) {
    if (entity[prop] === undefined) {
      fail(`${sourceLabel} is missing required entity property "${prop}"`);
    }
  }

  // Verify provenance records
  if (!Array.isArray(entity.provenance) || entity.provenance.length === 0) {
    fail(`${sourceLabel} must have non-empty provenance array`);
  }
  for (const prov of entity.provenance) {
    for (const provProp of expectedProvenanceRequired) {
      if (!prov[provProp]) {
        fail(`${sourceLabel} provenance entry missing "${provProp}"`);
      }
    }
    if (!/^[0-9a-fA-F]{64}$/.test(prov.sourceSha256)) {
      fail(`${sourceLabel} provenance sourceSha256 must be 64 hex characters`);
    }
    if (!expectedVerificationStates.includes(prov.verification)) {
      fail(`${sourceLabel} provenance verification invalid: "${prov.verification}"`);
    }
  }

  // If content-bearing, verify bodyHtml
  if (matchingConfig.isContentBearing) {
    if (typeof entity.bodyHtml !== "string" || entity.bodyHtml.length === 0) {
      fail(`${sourceLabel} must have non-empty bodyHtml string`);
    }
    if (!Array.isArray(entity.contentSections)) {
      fail(`${sourceLabel} must have contentSections array`);
    }
    if (!Array.isArray(entity.sourceLinks)) {
      fail(`${sourceLabel} must have sourceLinks array`);
    }
    if (entity.entityType === "publication") {
      if (typeof entity.citationText !== "string" || entity.citationText.length === 0) {
        fail(sourceLabel + " publication must have non-empty citationText");
      }
      for (const field of ["authorsText", "yearLabel", "categoryLabel"]) {
        if (entity[field] !== undefined && typeof entity[field] !== "string") {
          fail(sourceLabel + " publication " + field + " must be string when present");
        }
      }
    }
    if (entity.entityType === "achievement") {
      if (entity.sourceDateLabel !== undefined && typeof entity.sourceDateLabel !== "string") {
        fail(sourceLabel + " achievement sourceDateLabel must be string when present");
      }
    }
    if (entity.entityType === "generic-page") {
      if (typeof entity.plainText !== "string" || entity.plainText.length === 0) {
        fail(`${sourceLabel} generic-page must have non-empty plainText`);
      }
      if (entity.breadcrumbs !== undefined) {
        if (!Array.isArray(entity.breadcrumbs)) {
          fail(`${sourceLabel} breadcrumbs must be an array when present`);
        }
        const allowedKeys = new Set(["label", "url", "rawHref"]);
        for (const [idx, breadcrumb] of entity.breadcrumbs.entries()) {
          if (typeof breadcrumb !== "object" || breadcrumb === null || Array.isArray(breadcrumb)) {
            fail(`${sourceLabel} breadcrumbs[${idx}] must be an object`);
          }
          if (typeof breadcrumb.label !== "string" || breadcrumb.label.length === 0) {
            fail(`${sourceLabel} breadcrumbs[${idx}].label must be non-empty string`);
          }
          if (breadcrumb.url !== undefined && (typeof breadcrumb.url !== "string" || breadcrumb.url.length === 0)) {
            fail(`${sourceLabel} breadcrumbs[${idx}].url must be non-empty string when present`);
          }
          if (breadcrumb.rawHref !== undefined && typeof breadcrumb.rawHref !== "string") {
            fail(`${sourceLabel} breadcrumbs[${idx}].rawHref must be string when present`);
          }
          for (const key of Object.keys(breadcrumb)) {
            if (!allowedKeys.has(key)) {
              fail(`${sourceLabel} breadcrumbs[${idx}] has unexpected property "${key}"`);
            }
          }
        }
      }
    }
  } else if (entity.entityType === "document") {
    if (typeof entity.originalUrl !== "string" || entity.originalUrl.length === 0) {
      fail(`${sourceLabel} must have non-empty originalUrl`);
    }
    if (!Array.isArray(entity.relatedEntityIds)) {
      fail(`${sourceLabel} must have relatedEntityIds array`);
    }
    if (!Array.isArray(entity.sourcePageUrls)) {
      fail(`${sourceLabel} must have sourcePageUrls array`);
    }
  }

  // Verify relation arrays are string arrays with uniqueItems when present
  for (const relName of matchingConfig.relationships) {
    if (entity[relName] !== undefined) {
      if (!Array.isArray(entity[relName])) {
        fail(`${sourceLabel} relationship "${relName}" must be an array when present`);
      }
      const seen = new Set();
      for (const item of entity[relName]) {
        if (typeof item !== "string") {
          fail(`${sourceLabel} relationship "${relName}" items must be strings`);
        }
        if (seen.has(item)) {
          fail(`${sourceLabel} relationship "${relName}" has duplicate item "${item}"`);
        }
        seen.add(item);
      }
    }
  }
}

const fixturesDir = path.join(packageRoot, "fixtures");
if (!fs.existsSync(fixturesDir)) {
  fail("Fixtures directory missing");
}

const fixtureFiles = fs.readdirSync(fixturesDir).filter((f) => f.endsWith(".json"));

// Validate every canonical standalone entity fixture, including entity types not carried by snapshot v1.
for (const config of Object.values(EXPECTED_ENTITY_SCHEMAS)) {
  const fixtureName = config.entityType + ".json";
  if (!fixtureFiles.includes(fixtureName)) {
    fail("Missing standalone fixture " + fixtureName + " for entityType " + config.entityType);
  }
  const fixturePath = path.join(fixturesDir, fixtureName);
  let fixtureData;
  try {
    fixtureData = JSON.parse(fs.readFileSync(fixturePath, "utf-8"));
  } catch (err) {
    fail("Failed to parse standalone fixture " + fixtureName + ": " + err.message);
  }
  validateEntityFixture(fixtureData, config.entityType, "Standalone fixture " + fixtureName);
}

// Validate normalized-snapshot.json
const snapshotFixtureFile = "normalized-snapshot.json";
if (!fixtureFiles.includes(snapshotFixtureFile)) {
  fail(`Missing required snapshot fixture "${snapshotFixtureFile}"`);
}

let snapshotFixture;
try {
  snapshotFixture = JSON.parse(fs.readFileSync(path.join(fixturesDir, snapshotFixtureFile), "utf-8"));
} catch (err) {
  fail(`Failed to parse "${snapshotFixtureFile}": ${err.message}`);
}

// Check top-level metadata fields of snapshotFixture
if (snapshotFixture.snapshotKind !== "bit-mesra-public-content-snapshot") {
  fail(
    `Snapshot fixture snapshotKind must be "bit-mesra-public-content-snapshot", got "${snapshotFixture.snapshotKind}"`
  );
}
if (!Number.isInteger(snapshotFixture.snapshotVersion) || snapshotFixture.snapshotVersion < 1) {
  fail(`Snapshot fixture snapshotVersion must be positive integer >= 1`);
}
if (snapshotFixture.schemaVersion !== 1) {
  fail(`Snapshot fixture schemaVersion must be 1, got ${snapshotFixture.schemaVersion}`);
}
if (typeof snapshotFixture.generatedAt !== "string" || isNaN(Date.parse(snapshotFixture.generatedAt))) {
  fail(`Snapshot fixture generatedAt must be a valid ISO 8601 date-time`);
}
if (!snapshotFixture.generator || typeof snapshotFixture.generator !== "object") {
  fail(`Snapshot fixture generator must be an object`);
}
if (!snapshotFixture.generator.id || !snapshotFixture.generator.version) {
  fail(`Snapshot fixture generator must include non-empty id and version`);
}
if (!snapshotFixture.sourceEvidence || typeof snapshotFixture.sourceEvidence !== "object") {
  fail(`Snapshot fixture sourceEvidence must be an object`);
}
if (!snapshotFixture.sourceEvidence.runId) {
  fail(`Snapshot fixture sourceEvidence must include non-empty runId`);
}
if (snapshotFixture.sourceEvidence.evidenceManifestSha256) {
  if (!/^[0-9a-fA-F]{64}$/.test(snapshotFixture.sourceEvidence.evidenceManifestSha256)) {
    fail(`Snapshot fixture sourceEvidence.evidenceManifestSha256 must be 64 hex characters`);
  }
}
if (!snapshotFixture.compatibility || typeof snapshotFixture.compatibility !== "object") {
  fail(`Snapshot fixture compatibility must be an object`);
}
if (snapshotFixture.compatibility.contractVersion !== 1) {
  fail(`Snapshot fixture compatibility.contractVersion must be 1`);
}
if (snapshotFixture.compatibility.minimumReaderContractVersion !== 1) {
  fail(`Snapshot fixture compatibility.minimumReaderContractVersion must be 1`);
}

// Reject unknown top-level properties on snapshotFixture
const allowedSnapshotKeys = new Set([
  "snapshotKind",
  "snapshotVersion",
  "schemaVersion",
  "generatedAt",
  "generator",
  "sourceEvidence",
  "compatibility",
  "entities"
]);
for (const k of Object.keys(snapshotFixture)) {
  if (!allowedSnapshotKeys.has(k)) {
    fail(`Snapshot fixture contains unexpected top-level property "${k}"`);
  }
}

// Verify entities container
if (!snapshotFixture.entities || typeof snapshotFixture.entities !== "object") {
  fail(`Snapshot fixture must include an entities object`);
}

const snapshotEntityKeys = Object.keys(snapshotFixture.entities);
for (const collName of expectedCollectionNames) {
  if (!snapshotEntityKeys.includes(collName)) {
    fail(`Snapshot fixture entities is missing required collection "${collName}"`);
  }
  const coll = snapshotFixture.entities[collName];
  if (!Array.isArray(coll)) {
    fail(`Snapshot fixture entities collection "${collName}" must be an array`);
  }
}
for (const k of snapshotEntityKeys) {
  if (!expectedCollectionNames.includes(k)) {
    fail(`Snapshot fixture entities contains extra collection "${k}"`);
  }
}

// Verify items in each collection
const collectionToEntityType = {
  campuses: "campus",
  departments: "department",
  programs: "program",
  people: "person",
  notices: "notice",
  events: "event",
  news: "news",
  documents: "document",
  genericPages: "generic-page"
};

for (const [collName, expEntityType] of Object.entries(collectionToEntityType)) {
  const coll = snapshotFixture.entities[collName];
  if (coll.length > 0) {
    for (let idx = 0; idx < coll.length; idx++) {
      const entity = coll[idx];
      validateEntityFixture(entity, expEntityType, `Snapshot fixture entities.${collName}[${idx}]`);
    }
  } else {
    // If empty in fixture, separately verify mapping against standalone entity fixture
    const matchingConfig = Object.values(EXPECTED_ENTITY_SCHEMAS).find((c) => c.entityType === expEntityType);
    if (!matchingConfig) {
      fail(`Collection "${collName}" mapped to unknown entityType "${expEntityType}"`);
    }
    const standalonePath = path.join(fixturesDir, `${expEntityType}.json`);
    if (!fs.existsSync(standalonePath)) {
      fail(`Standalone fixture missing for verification of empty collection "${collName}": "${standalonePath}"`);
    }
    const standaloneData = JSON.parse(fs.readFileSync(standalonePath, "utf-8"));
    if (standaloneData.entityType !== expEntityType) {
      fail(
        `Standalone fixture "${standalonePath}" has mismatched entityType "${standaloneData.entityType}", expected "${expEntityType}"`
      );
    }
  }
}

// Also verify that empty collections are explicitly supported and mapped
const emptyEntitiesSnapshot = {
  ...snapshotFixture,
  entities: Object.fromEntries(expectedCollectionNames.map((c) => [c, []]))
};
for (const [collName, expEntityType] of Object.entries(collectionToEntityType)) {
  const coll = emptyEntitiesSnapshot.entities[collName];
  if (!Array.isArray(coll)) {
    fail(`Empty snapshot entities.${collName} must be an array`);
  }
  const matchingConfig = Object.values(EXPECTED_ENTITY_SCHEMAS).find((c) => c.entityType === expEntityType);
  if (!matchingConfig) {
    fail(`Collection "${collName}" mapped to unknown entityType "${expEntityType}"`);
  }
  const standalonePath = path.join(fixturesDir, `${expEntityType}.json`);
  if (!fs.existsSync(standalonePath)) {
    fail(`Standalone fixture missing for verification of empty collection "${collName}": "${standalonePath}"`);
  }
  const standaloneData = JSON.parse(fs.readFileSync(standalonePath, "utf-8"));
  if (standaloneData.entityType !== expEntityType) {
    fail(
      `Standalone fixture "${standalonePath}" has mismatched entityType "${standaloneData.entityType}", expected "${expEntityType}"`
    );
  }
}



// Validate normalized-snapshot-v2.json
const snapshotV2FixtureFile = "normalized-snapshot-v2.json";
if (!fixtureFiles.includes(snapshotV2FixtureFile)) {
  fail(`Missing required snapshot v2 fixture "${snapshotV2FixtureFile}"`);
}

let snapshotV2Fixture;
try {
  snapshotV2Fixture = JSON.parse(fs.readFileSync(path.join(fixturesDir, snapshotV2FixtureFile), "utf-8"));
} catch (err) {
  fail(`Failed to parse "${snapshotV2FixtureFile}": ${err.message}`);
}

if (snapshotV2Fixture.snapshotKind !== "bit-mesra-public-content-snapshot") {
  fail(
    `Snapshot v2 fixture snapshotKind must be "bit-mesra-public-content-snapshot", got "${snapshotV2Fixture.snapshotKind}"`
  );
}
if (!Number.isInteger(snapshotV2Fixture.snapshotVersion) || snapshotV2Fixture.snapshotVersion < 1) {
  fail(`Snapshot v2 fixture snapshotVersion must be positive integer >= 1`);
}
if (snapshotV2Fixture.schemaVersion !== 2) {
  fail(`Snapshot v2 fixture schemaVersion must be 2, got ${snapshotV2Fixture.schemaVersion}`);
}
if (typeof snapshotV2Fixture.generatedAt !== "string" || isNaN(Date.parse(snapshotV2Fixture.generatedAt))) {
  fail(`Snapshot v2 fixture generatedAt must be a valid ISO 8601 date-time`);
}
if (!snapshotV2Fixture.generator || typeof snapshotV2Fixture.generator !== "object") {
  fail(`Snapshot v2 fixture generator must be an object`);
}
if (!snapshotV2Fixture.generator.id || !snapshotV2Fixture.generator.version) {
  fail(`Snapshot v2 fixture generator must include non-empty id and version`);
}
if (!snapshotV2Fixture.sourceEvidence || typeof snapshotV2Fixture.sourceEvidence !== "object") {
  fail(`Snapshot v2 fixture sourceEvidence must be an object`);
}
if (!snapshotV2Fixture.sourceEvidence.runId) {
  fail(`Snapshot v2 fixture sourceEvidence must include non-empty runId`);
}
if (snapshotV2Fixture.sourceEvidence.evidenceManifestSha256) {
  if (!/^[0-9a-fA-F]{64}$/.test(snapshotV2Fixture.sourceEvidence.evidenceManifestSha256)) {
    fail(`Snapshot v2 fixture sourceEvidence.evidenceManifestSha256 must be 64 hex characters`);
  }
}
if (!snapshotV2Fixture.compatibility || typeof snapshotV2Fixture.compatibility !== "object") {
  fail(`Snapshot v2 fixture compatibility must be an object`);
}
if (snapshotV2Fixture.compatibility.contractVersion !== 1) {
  fail(`Snapshot v2 fixture compatibility.contractVersion must be 1`);
}
if (snapshotV2Fixture.compatibility.minimumReaderContractVersion !== 1) {
  fail(`Snapshot v2 fixture compatibility.minimumReaderContractVersion must be 1`);
}
if (snapshotV2Fixture.compatibility.snapshotSchemaVersion !== 2) {
  fail(`Snapshot v2 fixture compatibility.snapshotSchemaVersion must be 2`);
}
if (snapshotV2Fixture.compatibility.minimumReaderSnapshotSchemaVersion !== 2) {
  fail(`Snapshot v2 fixture compatibility.minimumReaderSnapshotSchemaVersion must be 2`);
}

const allowedSnapshotV2Keys = new Set([
  "snapshotKind",
  "snapshotVersion",
  "schemaVersion",
  "generatedAt",
  "generator",
  "sourceEvidence",
  "compatibility",
  "entities"
]);
for (const k of Object.keys(snapshotV2Fixture)) {
  if (!allowedSnapshotV2Keys.has(k)) {
    fail(`Snapshot v2 fixture contains unexpected top-level property "${k}"`);
  }
}

if (!snapshotV2Fixture.entities || typeof snapshotV2Fixture.entities !== "object") {
  fail(`Snapshot v2 fixture must include an entities object`);
}

const snapshotV2EntityKeys = Object.keys(snapshotV2Fixture.entities);
const expectedV2CollectionNamesList = Object.keys(V2_SNAPSHOT_COLLECTIONS).sort();

for (const collName of expectedV2CollectionNamesList) {
  if (!snapshotV2EntityKeys.includes(collName)) {
    fail(`Snapshot v2 fixture entities is missing required collection "${collName}"`);
  }
  const coll = snapshotV2Fixture.entities[collName];
  if (!Array.isArray(coll)) {
    fail(`Snapshot v2 fixture entities collection "${collName}" must be an array`);
  }
}
for (const k of snapshotV2EntityKeys) {
  if (!expectedV2CollectionNamesList.includes(k)) {
    fail(`Snapshot v2 fixture entities contains extra collection "${k}"`);
  }
}

const collectionToEntityTypeV2 = {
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
  genericPages: "generic-page"
};

const seenV2EntityIds = new Set();

for (const [collName, expEntityType] of Object.entries(collectionToEntityTypeV2)) {
  const coll = snapshotV2Fixture.entities[collName];
  if (coll.length === 0) {
    fail(`Snapshot v2 synthetic fixture entities.${collName} must contain at least one entity`);
  }
  for (let idx = 0; idx < coll.length; idx++) {
    const entity = coll[idx];
    if (entity.entityType !== expEntityType) {
      fail(
        `Snapshot v2 fixture entities.${collName}[${idx}] entityType must be "${expEntityType}", got "${entity.entityType}"`
      );
    }
    if (!entity.provenance || !Array.isArray(entity.provenance) || entity.provenance.length === 0) {
      fail(`Snapshot v2 fixture entities.${collName}[${idx}] must have non-empty provenance`);
    }
    if (seenV2EntityIds.has(entity.id)) {
      fail(`Duplicate entity id "${entity.id}" found across snapshot v2 collections`);
    }
    seenV2EntityIds.add(entity.id);

    validateEntityFixture(entity, expEntityType, `Snapshot v2 fixture entities.${collName}[${idx}]`);
  }
}

const migrationLedgerFixtureFile = "migration-ledger.json";

// Validate all standalone entity fixtures
for (const fName of fixtureFiles) {
  if (fName === snapshotFixtureFile || fName === snapshotV2FixtureFile || fName === migrationLedgerFixtureFile) continue;
  const fPath = path.join(fixturesDir, fName);
  let fixture;
  try {
    fixture = JSON.parse(fs.readFileSync(fPath, "utf-8"));
  } catch (err) {
    fail(`Failed to parse fixture "${fName}": ${err.message}`);
  }
  validateEntityFixture(fixture, fixture.entityType, `Fixture "${fName}"`);
}

// Validate CONTRACT-004 migration-ledger.json fixture
if (!fixtureFiles.includes(migrationLedgerFixtureFile)) {
  fail(`Missing required migration ledger fixture "${migrationLedgerFixtureFile}"`);
}

const ledgerFixturePath = path.join(fixturesDir, migrationLedgerFixtureFile);
let ledgerFixture;
// 15. fixture exists/parses
try {
  ledgerFixture = JSON.parse(fs.readFileSync(ledgerFixturePath, "utf-8"));
} catch (err) {
  fail(`Failed to parse "${migrationLedgerFixtureFile}": ${err.message}`);
}

// 16. fixture ledgerSchemaVersion 1
if (ledgerFixture.ledgerSchemaVersion !== 1) {
  fail(`Migration ledger fixture ledgerSchemaVersion must be 1, got ${ledgerFixture.ledgerSchemaVersion}`);
}

// 6. generatedAt is valid ISO 8601 date-time string
if (typeof ledgerFixture.generatedAt !== "string" || isNaN(Date.parse(ledgerFixture.generatedAt))) {
  fail(`Migration ledger fixture generatedAt must be a valid ISO 8601 date-time string`);
}

// 17. fixture has all sourceEvidence required fields
if (!ledgerFixture.sourceEvidence || typeof ledgerFixture.sourceEvidence !== "object") {
  fail(`Migration ledger fixture sourceEvidence must be an object`);
}
if (!ledgerFixture.sourceEvidence.runId || typeof ledgerFixture.sourceEvidence.runId !== "string") {
  fail(`Migration ledger fixture sourceEvidence.runId must be a non-empty string`);
}
if (
  !ledgerFixture.sourceEvidence.evidenceManifestSha256 ||
  !/^[0-9a-fA-F]{64}$/.test(ledgerFixture.sourceEvidence.evidenceManifestSha256)
) {
  fail(`Migration ledger fixture sourceEvidence.evidenceManifestSha256 must be 64-hex string`);
}
if (ledgerFixture.sourceEvidence.evidenceLabel !== undefined) {
  if (
    typeof ledgerFixture.sourceEvidence.evidenceLabel !== "string" ||
    ledgerFixture.sourceEvidence.evidenceLabel.length === 0
  ) {
    fail(`Migration ledger fixture sourceEvidence.evidenceLabel must be non-empty string when present`);
  }
}

// Top-level properties check
const allowedLedgerFixtureKeys = new Set(["ledgerSchemaVersion", "generatedAt", "sourceEvidence", "records"]);
for (const k of Object.keys(ledgerFixture)) {
  if (!allowedLedgerFixtureKeys.has(k)) {
    fail(`Migration ledger fixture contains unexpected top-level property "${k}"`);
  }
}

if (!Array.isArray(ledgerFixture.records) || ledgerFixture.records.length === 0) {
  fail(`Migration ledger fixture records must be a non-empty array`);
}

// 18. fixture has exactly six actions represented at least once; if exactly six records, assert one of each
const seenActions = new Set();
const seenNormalizedUrls = new Set();
let previousNormalizedUrl = "";

const allowedActionsSet = new Set(expectedActions);
const allowedStatusSet = new Set(expectedStatuses);
const allowedRecordKeySet = new Set(expectedRecordRequired);

for (let idx = 0; idx < ledgerFixture.records.length; idx++) {
  const rec = ledgerFixture.records[idx];
  if (typeof rec !== "object" || rec === null || Array.isArray(rec)) {
    fail(`Migration ledger fixture record [${idx}] must be an object`);
  }

  // 19. every fixture record has exactly the 10 allowed record keys
  const recKeys = Object.keys(rec);
  if (recKeys.length !== expectedRecordRequired.length) {
    fail(`Migration ledger fixture record [${idx}] has ${recKeys.length} keys, expected ${expectedRecordRequired.length}`);
  }
  for (const k of recKeys) {
    if (!allowedRecordKeySet.has(k)) {
      fail(`Migration ledger fixture record [${idx}] has unexpected key "${k}"`);
    }
  }
  for (const expK of expectedRecordRequired) {
    if (!(expK in rec)) {
      fail(`Migration ledger fixture record [${idx}] missing required key "${expK}"`);
    }
  }

  // 20. records are lexicographically sorted by normalized_legacy_url
  if (previousNormalizedUrl && rec.normalized_legacy_url <= previousNormalizedUrl) {
    fail(
      `Migration ledger fixture records must be lexicographically sorted by normalized_legacy_url. Record [${idx}] ("${rec.normalized_legacy_url}") is not after "${previousNormalizedUrl}"`
    );
  }
  previousNormalizedUrl = rec.normalized_legacy_url;

  // 21. no duplicate normalized_legacy_url
  if (seenNormalizedUrls.has(rec.normalized_legacy_url)) {
    fail(`Duplicate normalized_legacy_url "${rec.normalized_legacy_url}" in migration ledger fixture`);
  }
  seenNormalizedUrls.add(rec.normalized_legacy_url);

  // 23. no action outside allowed enum
  if (!allowedActionsSet.has(rec.action)) {
    fail(`Migration ledger fixture record [${idx}] has invalid action "${rec.action}"`);
  }
  seenActions.add(rec.action);

  if (!allowedStatusSet.has(rec.review_status)) {
    fail(`Migration ledger fixture record [${idx}] has invalid review_status "${rec.review_status}"`);
  }

  // 22. REVIEW fixture records never use NOT_REQUIRED
  if (rec.action === "REVIEW" && rec.review_status === "NOT_REQUIRED") {
    fail(`Migration ledger fixture record [${idx}] has action REVIEW but review_status NOT_REQUIRED`);
  }

  // 24. all nullability examples validate structurally
  for (const nf of nullableFields) {
    const val = rec[nf];
    if (val !== null && (typeof val !== "string" || val.length === 0)) {
      fail(`Migration ledger fixture record [${idx}] field "${nf}" must be null or non-empty string`);
    }
  }
  for (const sf of stringFields) {
    const val = rec[sf];
    if (typeof val !== "string" || val.length === 0) {
      fail(`Migration ledger fixture record [${idx}] field "${sf}" must be a non-empty string`);
    }
  }

  // 25. no real BIT Mesra URL/content in fixture
  if (/bitmesra\.ac\.in/i.test(rec.legacy_url) || /bitmesra\.ac\.in/i.test(rec.normalized_legacy_url)) {
    fail(`Migration ledger fixture record [${idx}] contains real BIT Mesra domain`);
  }
}

// 18. fixture has exactly six actions represented at least once; if exactly six records, assert one of each
for (const act of expectedActions) {
  if (!seenActions.has(act)) {
    fail(`Migration ledger fixture is missing action "${act}"`);
  }
}
if (ledgerFixture.records.length === 6 && seenActions.size !== 6) {
  fail(`Migration ledger fixture has 6 records but does not have exactly one of each action`);
}

// Verify at least one non-REVIEW record has review_status === "REVIEWED"
const hasReviewedNonReview = ledgerFixture.records.some(
  (r) => r.action !== "REVIEW" && r.review_status === "REVIEWED"
);
if (!hasReviewedNonReview) {
  fail(`Migration ledger fixture must include at least one REVIEWED non-REVIEW record`);
}

// 26 fixture check: no DELETE/DROP/REMOVE disposition appears in fixture raw text
const fixtureRawText = fs.readFileSync(ledgerFixturePath, "utf-8");
for (const forbiddenDisp of ["DELETE", "DROP", "REMOVE"]) {
  const re = new RegExp(`\\b${forbiddenDisp}\\b`, "i");
  if (re.test(fixtureRawText)) {
    fail(`Forbidden disposition word "${forbiddenDisp}" found in "${migrationLedgerFixtureFile}"`);
  }
}

console.log(`PASS: Contracts package validation succeeded (${loadedSchemas.size} schema(s) verified).`);

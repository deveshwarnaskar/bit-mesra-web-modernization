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

// 3. Validate manifest paths are deterministic relative paths and files exist
const seenIds = new Set();
const loadedSchemas = new Map();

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

  let schema;
  try {
    const raw = fs.readFileSync(fullPath, "utf-8");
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

  // Check $id
  if (typeof schema.$id !== "string" || schema.$id.trim().length === 0) {
    fail(`Schema in "${relativePath}" must have a non-empty string "$id"`);
  }

  // Reject duplicate $id values
  if (seenIds.has(schema.$id)) {
    fail(`Duplicate schema $id detected: "${schema.$id}" in "${relativePath}"`);
  }
  seenIds.add(schema.$id);

  loadedSchemas.set(relativePath, schema);
}

// 4. Verify common.schema.json and its required $defs
const commonSchemaRelPath = "schemas/v1/common.schema.json";
const commonSchema = loadedSchemas.get(commonSchemaRelPath);
if (!commonSchema) {
  fail(`Manifest must include "${commonSchemaRelPath}"`);
}

if (typeof commonSchema.$defs !== "object" || commonSchema.$defs === null) {
  fail("common.schema.json must contain a \"$defs\" object");
}

const requiredDefs = ["verificationState", "contentStatus", "sourceProvenance", "baseEntity"];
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

// Verification of sourceProvenance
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

console.log(`PASS: Contracts package validation succeeded (${manifest.schemas.length} schema(s) verified).`);

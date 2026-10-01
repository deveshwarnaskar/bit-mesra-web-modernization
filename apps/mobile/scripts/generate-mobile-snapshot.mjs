import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { constants as zlibConstants, gzipSync } from "node:zlib";

const COLLECTIONS = [
  "campuses",
  "departments",
  "programs",
  "people",
  "notices",
  "events",
  "news",
  "achievements",
  "publications",
  "documents",
  "genericPages",
];

function fail(message) {
  console.error(message);
  process.exit(1);
}

function utf16Length(value) {
  return value.length;
}

let sanitizedSessionIdentifierCount = 0;

const EPHEMERAL_SESSION_IDENTIFIER_RE =
  /(?:;\s*jsessionid|[?&]\s*(?:jsessionid|sessionid|phpsessid|connect\.sid))=[A-Za-z0-9._~-]+/gi;

function sanitizeEphemeralSessionIdentifiers(value) {
  if (typeof value === "string") {
    const sanitized = value.replace(
      EPHEMERAL_SESSION_IDENTIFIER_RE,
      () => {
        sanitizedSessionIdentifierCount += 1;
        return "";
      }
    );
    return sanitized.replace(/\?&/g, "?").replace(/&&/g, "&");
  }
  if (Array.isArray(value)) {
    return value.map(sanitizeEphemeralSessionIdentifiers);
  }
  if (value && typeof value === "object") {
    return Object.fromEntries(
      Object.entries(value).map(([key, item]) => [
        key,
        sanitizeEphemeralSessionIdentifiers(item),
      ])
    );
  }
  return value;
}

function normalizeSearchText(parts) {
  return parts
    .filter((value) => typeof value === "string" && value.trim())
    .join(" ")
    .replace(/<[^>]*>/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function buildSearchDocument(entity) {
  const structured = [
    entity.title,
    entity.summary,
    entity.slug,
    ...(Array.isArray(entity.tags) ? entity.tags : []),
    ...(Array.isArray(entity.audienceIds) ? entity.audienceIds : []),
    entity.code,
    entity.locationLabel,
    entity.address,
    entity.city,
    entity.state,
    entity.pincode,
    entity.programCode,
    entity.degreeLevel,
    entity.duration,
    entity.designation,
    entity.role,
    entity.qualifications,
    entity.workExperience,
    entity.officeAddress,
    ...(Array.isArray(entity.researchAreas) ? entity.researchAreas : []),
    entity.noticeNumber,
    entity.sourceDateLabel,
    entity.publishedAt,
    entity.startsAt,
    entity.endsAt,
    entity.location,
    entity.citationText,
    entity.authorsText,
    entity.yearLabel,
    entity.categoryLabel,
    entity.filename,
    entity.mimeType,
    entity.originalUrl,
    entity.plainText,
    entity.routeFamily,
    entity.sourcePath,
  ];

  return {
    id: entity.id,
    entityType: entity.entityType,
    title: entity.title,
    ...(entity.summary ? { summary: entity.summary } : {}),
    ...(entity.sourcePath ? { sourcePath: entity.sourcePath } : {}),
    sourceUrl: entity.provenance?.[0]?.sourceUrl,
    searchText: normalizeSearchText(structured),
  };
}

function encodeEntity(original) {
  const entity = structuredClone(original);
  const bodyHtml = entity.bodyHtml;
  const sections = entity.contentSections;

  if (typeof bodyHtml !== "string" || !Array.isArray(sections)) {
    return entity;
  }

  const bodies = sections.map((section) =>
    section && typeof section === "object" ? section.bodyHtml : undefined
  );

  if (
    bodies.length !== sections.length ||
    bodies.some((body) => typeof body !== "string") ||
    bodies.join("") !== bodyHtml
  ) {
    return entity;
  }

  entity.contentSections = sections.map((section, index) => {
    const metadata = { ...section };
    delete metadata.bodyHtml;
    return {
      ...metadata,
      _bodyUtf16Length: utf16Length(bodies[index]),
    };
  });
  entity._mobileSectionEncoding = "body-slices-v1";
  return entity;
}

function decodeEntity(projected) {
  if (projected?._mobileSectionEncoding !== "body-slices-v1") {
    return structuredClone(projected);
  }

  const contentSections = projected.contentSections;
  const bodyHtml = projected.bodyHtml;
  const rest = { ...projected };
  delete rest._mobileSectionEncoding;
  delete rest.contentSections;
  delete rest.bodyHtml;

  if (typeof bodyHtml !== "string" || !Array.isArray(contentSections)) {
    fail("Invalid projected entity: encoded sections require bodyHtml and array");
  }

  let cursor = 0;
  const restored = contentSections.map((section) => {
    const { _bodyUtf16Length, ...metadata } = section;
    if (!Number.isInteger(_bodyUtf16Length) || _bodyUtf16Length < 0) {
      fail("Invalid projected section body length");
    }
    const next = cursor + _bodyUtf16Length;
    const restoredSection = {
      ...metadata,
      bodyHtml: bodyHtml.slice(cursor, next),
    };
    cursor = next;
    return restoredSection;
  });

  if (cursor !== bodyHtml.length) {
    fail("Projected section lengths do not reconstruct bodyHtml exactly");
  }

  return {
    ...rest,
    bodyHtml,
    contentSections: restored,
  };
}

const MAX_COLLECTION_CHUNK_BYTES = 8 * 1024 * 1024;
const MAX_SINGLE_ENTITY_BYTES = 45 * 1024 * 1024;

function compressJsonText(rendered) {
  const rawBytes = Buffer.byteLength(rendered);
  const gzipBytes = gzipSync(Buffer.from(rendered, "utf8"), {
    level: zlibConstants.Z_BEST_COMPRESSION,
    mtime: 0,
  });
  const base64 = gzipBytes.toString("base64");
  return {
    rawBytes,
    gzipBytes: gzipBytes.length,
    base64,
    encodedBytes: Buffer.byteLength(base64),
  };
}

function renderCompressedModule(base64, label) {
  return [
    `/* Generated compressed snapshot payload: ${label}. Do not hand-edit. */`,
    `export default ${JSON.stringify(base64)};`,
    "",
  ].join("\n");
}

function writeCollectionChunks(outputDir, collection, items) {
  const chunks = [];
  let currentItems = [];
  let currentBytes = 2;

  for (const item of items) {
    const renderedItem = JSON.stringify(item);
    const itemBytes = Buffer.byteLength(renderedItem);
    if (itemBytes > MAX_SINGLE_ENTITY_BYTES) {
      fail(
        `Projected ${collection} entity exceeds the 45 MB single-file safety limit`
      );
    }

    const separatorBytes = currentItems.length > 0 ? 1 : 0;
    if (
      currentItems.length > 0 &&
      currentBytes + separatorBytes + itemBytes > MAX_COLLECTION_CHUNK_BYTES
    ) {
      chunks.push(currentItems);
      currentItems = [];
      currentBytes = 2;
    }

    currentItems.push(renderedItem);
    currentBytes += (currentItems.length > 1 ? 1 : 0) + itemBytes;
  }

  if (currentItems.length > 0 || items.length === 0) {
    chunks.push(currentItems);
  }

  const files = [];
  let bytes = 0;
  let compressedBytes = 0;
  let encodedBytes = 0;

  for (let index = 0; index < chunks.length; index += 1) {
    const filename =
      collection +
      "." +
      String(index).padStart(3, "0") +
      ".compressed.ts";
    const rendered = "[" + chunks[index].join(",") + "]";
    const compressed = compressJsonText(rendered);

    fs.writeFileSync(
      path.join(outputDir, filename),
      renderCompressedModule(compressed.base64, filename),
      "utf8"
    );
    files.push(filename);
    bytes += compressed.rawBytes;
    compressedBytes += compressed.gzipBytes;
    encodedBytes += compressed.encodedBytes;
  }

  return { files, bytes, compressedBytes, encodedBytes };
}

function writeGeneratedCollectionLoaders(
  outputDir,
  collectionFiles,
  searchIndexFile
) {
  const lines = [
    "/* Generated by scripts/generate-mobile-snapshot.mjs. Do not hand-edit. */",
    'import type { ContentCollectionName } from "../repository";',
    "",
    "declare const require: (modulePath: string) => unknown;",
    "",
    "function loadCompressedString(moduleValue: unknown): string {",
    '  if (typeof moduleValue === "string") return moduleValue;',
    "  if (",
    "    moduleValue &&",
    '    typeof moduleValue === "object" &&',
    '    "default" in moduleValue &&',
    '    typeof (moduleValue as { default?: unknown }).default === "string"',
    "  ) {",
    "    return (moduleValue as { default: string }).default;",
    "  }",
    '  throw new Error("Generated compressed snapshot module is invalid");',
    "}",
    "",
    "export const REAL_SNAPSHOT_COLLECTION_COMPRESSED_LOADERS: Readonly<",
    "  Record<ContentCollectionName, () => readonly string[]>",
    "> = {",
  ];

  for (const collection of COLLECTIONS) {
    const files = collectionFiles[collection];
    lines.push(`  ${collection}: () => Object.freeze([`);
    for (const filename of files) {
      const modulePath = "./" + filename.replace(/\.ts$/, "");
      lines.push(
        `    loadCompressedString(require(${JSON.stringify(modulePath)})),`
      );
    }
    lines.push("  ]),");
  }

  const searchModulePath = "./" + searchIndexFile.replace(/\.ts$/, "");
  lines.push("};", "");
  lines.push(
    "export function loadRealSnapshotSearchCompressed(): string {"
  );
  lines.push(
    `  return loadCompressedString(require(${JSON.stringify(searchModulePath)}));`
  );
  lines.push("}", "");

  fs.writeFileSync(
    path.join(outputDir, "generatedCompressedLoaders.ts"),
    lines.join("\n"),
    "utf8"
  );
}

const [inputArg, outputArg] = process.argv.slice(2);
if (!inputArg || !outputArg) {
  fail(
    "Usage: node scripts/generate-mobile-snapshot.mjs " +
      "<normalized-snapshot-v2.json> <output-dir>"
  );
}

const inputPath = path.resolve(inputArg);
const outputDir = path.resolve(outputArg);
if (!fs.statSync(inputPath).isFile()) {
  fail("Input snapshot is not a file");
}

const inputBytes = fs.readFileSync(inputPath);
const sourceSha256 = crypto.createHash("sha256").update(inputBytes).digest("hex");
const snapshot = JSON.parse(inputBytes.toString("utf8"));

if (
  snapshot.snapshotKind !== "bit-mesra-public-content-snapshot" ||
  snapshot.schemaVersion !== 2 ||
  !snapshot.entities ||
  typeof snapshot.entities !== "object"
) {
  fail("Input is not a normalized snapshot v2 payload");
}

for (const collection of COLLECTIONS) {
  if (!Array.isArray(snapshot.entities[collection])) {
    fail(`Missing normalized collection: ${collection}`);
  }
}

fs.rmSync(outputDir, { recursive: true, force: true });
fs.mkdirSync(outputDir, { recursive: true });

const metadata = {
  snapshotKind: snapshot.snapshotKind,
  snapshotVersion: snapshot.snapshotVersion,
  schemaVersion: snapshot.schemaVersion,
  generatedAt: snapshot.generatedAt,
  generator: snapshot.generator,
  sourceEvidence: snapshot.sourceEvidence,
  compatibility: snapshot.compatibility,
};
fs.writeFileSync(
  path.join(outputDir, "metadata.json"),
  JSON.stringify(metadata),
  "utf8"
);

let projectedBytes = 0;
let compressedCollectionBytes = 0;
let encodedCollectionBytes = 0;
let entityCount = 0;
let encodedEntityCount = 0;
const collectionCounts = {};
const collectionFiles = {};
const searchDocuments = [];

for (const collection of COLLECTIONS) {
  const sourceItems = snapshot.entities[collection];
  const sanitizedItems = sourceItems.map(sanitizeEphemeralSessionIdentifiers);
  const projectedItems = sanitizedItems.map(encodeEntity);
  searchDocuments.push(...sanitizedItems.map(buildSearchDocument));

  for (let index = 0; index < projectedItems.length; index += 1) {
    const restored = decodeEntity(projectedItems[index]);
    try {
      assert.deepStrictEqual(restored, sanitizedItems[index]);
    } catch {
      fail(
        `Lossless projection check failed for ${collection} item ${index}`
      );
    }
    if (projectedItems[index]?._mobileSectionEncoding) {
      encodedEntityCount += 1;
    }
  }

  const chunkResult = writeCollectionChunks(
    outputDir,
    collection,
    projectedItems
  );
  projectedBytes += chunkResult.bytes;
  compressedCollectionBytes += chunkResult.compressedBytes;
  encodedCollectionBytes += chunkResult.encodedBytes;
  entityCount += projectedItems.length;
  collectionCounts[collection] = projectedItems.length;
  collectionFiles[collection] = chunkResult.files;
}

const searchIndexRendered = JSON.stringify(searchDocuments);
const compressedSearchIndex = compressJsonText(searchIndexRendered);
const searchIndexFile = "searchIndex.compressed.ts";
fs.writeFileSync(
  path.join(outputDir, searchIndexFile),
  renderCompressedModule(compressedSearchIndex.base64, searchIndexFile),
  "utf8"
);

writeGeneratedCollectionLoaders(
  outputDir,
  collectionFiles,
  searchIndexFile
);

const manifest = {
  projectionFormat: "bit-mesra-mobile-snapshot-projection",
  projectionVersion: 2,
  compressionFormat: "gzip-base64-v1",
  sourceSnapshotSha256: sourceSha256,
  sourceSnapshotBytes: inputBytes.length,
  projectedCollectionBytes: projectedBytes,
  compressedCollectionBytes,
  encodedCollectionBytes,
  searchIndexBytes: compressedSearchIndex.rawBytes,
  compressedSearchIndexBytes: compressedSearchIndex.gzipBytes,
  encodedSearchIndexBytes: compressedSearchIndex.encodedBytes,
  searchIndexFile,
  entityCount,
  encodedEntityCount,
  sanitizedSessionIdentifierCount,
  collectionCounts,
  collectionFiles,
  maxCollectionChunkBytes: MAX_COLLECTION_CHUNK_BYTES,
  sourceEvidence: snapshot.sourceEvidence,
};

fs.writeFileSync(
  path.join(outputDir, "manifest.json"),
  JSON.stringify(manifest, null, 2) + "\n",
  "utf8"
);

console.log(
  JSON.stringify(
    {
      sourceSnapshotSha256: sourceSha256,
      sourceSnapshotBytes: inputBytes.length,
      projectedCollectionBytes: projectedBytes,
      compressedCollectionBytes,
      encodedCollectionBytes,
      searchIndexBytes: compressedSearchIndex.rawBytes,
      compressedSearchIndexBytes: compressedSearchIndex.gzipBytes,
      encodedSearchIndexBytes: compressedSearchIndex.encodedBytes,
      entityCount,
      encodedEntityCount,
      sanitizedSessionIdentifierCount,
      collectionCounts,
      collectionFiles,
    },
    null,
    2
  )
);


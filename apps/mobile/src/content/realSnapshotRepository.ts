import metadataJson from "./realSnapshotData/metadata.json";
import manifestJson from "./realSnapshotData/manifest.json";
import {
  REAL_SNAPSHOT_COLLECTION_COMPRESSED_LOADERS,
  loadRealSnapshotSearchCompressed,
} from "./realSnapshotData/generatedCompressedLoaders";
import type { PublicContentEntity, SnapshotSourceEvidence } from "./contracts";
import { parseCompressedJsonArray } from "./compressedPayload";
import {
  COLLECTION_ENTITY_TYPE_MAP,
  CONTENT_COLLECTION_NAMES,
  ContentRepositoryContractError,
  type CollectionEntityMap,
  type ContentCollectionName,
  type ContentSearchDocument,
  type MobileContentRepository,
  type SnapshotMetadata,
} from "./repository";

const SHA256_HEX_REGEX = /^[0-9a-f]{64}$/i;

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

function deepFreeze<T>(value: T): T {
  if (!value || typeof value !== "object" || Object.isFrozen(value)) {
    return value;
  }

  Object.freeze(value);
  for (const child of Object.values(value as Record<string, unknown>)) {
    if (child && typeof child === "object" && !Object.isFrozen(child)) {
      deepFreeze(child);
    }
  }
  return value;
}

function validateMetadata(value: unknown): SnapshotMetadata {
  if (!isRecord(value)) {
    throw new ContentRepositoryContractError(
      "Real snapshot metadata must be an object"
    );
  }

  if (value.snapshotKind !== "bit-mesra-public-content-snapshot") {
    throw new ContentRepositoryContractError(
      "Real snapshot metadata has an invalid snapshotKind"
    );
  }
  if (
    value.schemaVersion !== 2 ||
    typeof value.snapshotVersion !== "number" ||
    !Number.isInteger(value.snapshotVersion) ||
    value.snapshotVersion < 1 ||
    typeof value.generatedAt !== "string" ||
    !value.generatedAt
  ) {
    throw new ContentRepositoryContractError(
      "Real snapshot metadata has invalid version or generatedAt fields"
    );
  }

  const generator = value.generator;
  const sourceEvidence = value.sourceEvidence;
  const compatibility = value.compatibility;

  if (
    !isRecord(generator) ||
    typeof generator.id !== "string" ||
    typeof generator.version !== "string"
  ) {
    throw new ContentRepositoryContractError(
      "Real snapshot metadata has an invalid generator"
    );
  }

  if (
    !isRecord(sourceEvidence) ||
    typeof sourceEvidence.runId !== "string" ||
    !sourceEvidence.runId ||
    (sourceEvidence.evidenceManifestSha256 !== undefined &&
      (typeof sourceEvidence.evidenceManifestSha256 !== "string" ||
        !SHA256_HEX_REGEX.test(sourceEvidence.evidenceManifestSha256)))
  ) {
    throw new ContentRepositoryContractError(
      "Real snapshot metadata has invalid sourceEvidence"
    );
  }

  if (
    !isRecord(compatibility) ||
    compatibility.contractVersion !== 1 ||
    compatibility.minimumReaderContractVersion !== 1 ||
    compatibility.snapshotSchemaVersion !== 2 ||
    compatibility.minimumReaderSnapshotSchemaVersion !== 2
  ) {
    throw new ContentRepositoryContractError(
      "Real snapshot metadata has incompatible contract versions"
    );
  }

  return deepFreeze({
    snapshotKind: "bit-mesra-public-content-snapshot",
    snapshotVersion: value.snapshotVersion,
    schemaVersion: 2,
    generatedAt: value.generatedAt,
    generator: {
      id: generator.id,
      version: generator.version,
    },
    sourceEvidence: {
      runId: sourceEvidence.runId,
      evidenceManifestSha256:
        typeof sourceEvidence.evidenceManifestSha256 === "string"
          ? sourceEvidence.evidenceManifestSha256
          : undefined,
      evidenceLabel:
        typeof sourceEvidence.evidenceLabel === "string"
          ? sourceEvidence.evidenceLabel
          : undefined,
    },
    compatibility: {
      contractVersion: 1,
      minimumReaderContractVersion: 1,
      snapshotSchemaVersion: 2,
      minimumReaderSnapshotSchemaVersion: 2,
    },
  });
}

export interface MobileSnapshotProjectionManifest {
  readonly projectionFormat: "bit-mesra-mobile-snapshot-projection";
  readonly projectionVersion: 2;
  readonly compressionFormat: "gzip-base64-v1";
  readonly sourceSnapshotSha256: string;
  readonly sourceSnapshotBytes: number;
  readonly projectedCollectionBytes: number;
  readonly compressedCollectionBytes: number;
  readonly encodedCollectionBytes: number;
  readonly searchIndexBytes: number;
  readonly compressedSearchIndexBytes: number;
  readonly encodedSearchIndexBytes: number;
  readonly searchIndexFile: string;
  readonly entityCount: number;
  readonly encodedEntityCount: number;
  readonly sanitizedSessionIdentifierCount: number;
  readonly collectionCounts: Readonly<Record<ContentCollectionName, number>>;
  readonly collectionFiles: Readonly<
    Record<ContentCollectionName, readonly string[]>
  >;
  readonly maxCollectionChunkBytes: number;
  readonly sourceEvidence: SnapshotSourceEvidence;
}

function validateManifest(value: unknown): MobileSnapshotProjectionManifest {
  if (!isRecord(value)) {
    throw new ContentRepositoryContractError(
      "Mobile snapshot projection manifest must be an object"
    );
  }
  if (
    value.projectionFormat !== "bit-mesra-mobile-snapshot-projection" ||
    value.projectionVersion !== 2 ||
    value.compressionFormat !== "gzip-base64-v1" ||
    typeof value.sourceSnapshotSha256 !== "string" ||
    !SHA256_HEX_REGEX.test(value.sourceSnapshotSha256) ||
    typeof value.sourceSnapshotBytes !== "number" ||
    typeof value.projectedCollectionBytes !== "number" ||
    typeof value.compressedCollectionBytes !== "number" ||
    typeof value.encodedCollectionBytes !== "number" ||
    typeof value.searchIndexBytes !== "number" ||
    typeof value.compressedSearchIndexBytes !== "number" ||
    typeof value.encodedSearchIndexBytes !== "number" ||
    typeof value.searchIndexFile !== "string" ||
    value.searchIndexFile !== "searchIndex.compressed.ts" ||
    typeof value.entityCount !== "number" ||
    typeof value.encodedEntityCount !== "number" ||
    typeof value.sanitizedSessionIdentifierCount !== "number" ||
    !Number.isInteger(value.sanitizedSessionIdentifierCount) ||
    value.sanitizedSessionIdentifierCount < 0 ||
    !isRecord(value.collectionCounts) ||
    !isRecord(value.collectionFiles) ||
    typeof value.maxCollectionChunkBytes !== "number" ||
    !Number.isInteger(value.maxCollectionChunkBytes) ||
    value.maxCollectionChunkBytes < 1 ||
    value.maxCollectionChunkBytes > 50 * 1024 * 1024 ||
    !isRecord(value.sourceEvidence) ||
    typeof value.sourceEvidence.runId !== "string" ||
    !value.sourceEvidence.runId ||
    typeof value.sourceEvidence.evidenceManifestSha256 !== "string" ||
    !SHA256_HEX_REGEX.test(value.sourceEvidence.evidenceManifestSha256)
  ) {
    throw new ContentRepositoryContractError(
      "Mobile snapshot projection manifest is malformed"
    );
  }

  const collectionCounts = {} as Record<ContentCollectionName, number>;
  const collectionFiles = {} as Record<ContentCollectionName, readonly string[]>;
  const seenChunkFiles = new Set<string>();
  let total = 0;
  for (const collection of CONTENT_COLLECTION_NAMES) {
    const count = value.collectionCounts[collection];
    if (typeof count !== "number" || !Number.isInteger(count) || count < 0) {
      throw new ContentRepositoryContractError(
        `Projection manifest has invalid count for ${collection}`
      );
    }
    collectionCounts[collection] = count;

    const files = value.collectionFiles[collection];
    if (
      !Array.isArray(files) ||
      files.length === 0 ||
      !files.every(
        (filename): filename is string =>
          typeof filename === "string" &&
          new RegExp(`^${collection}\\.\\d{3}\\.compressed\.ts$`).test(filename)
      )
    ) {
      throw new ContentRepositoryContractError(
        `Projection manifest has invalid chunk files for ${collection}`
      );
    }
    for (const filename of files) {
      if (seenChunkFiles.has(filename)) {
        throw new ContentRepositoryContractError(
          `Projection manifest reuses chunk file: ${filename}`
        );
      }
      seenChunkFiles.add(filename);
    }
    collectionFiles[collection] = Object.freeze([...files]);
    total += count;
  }

  if (total !== value.entityCount) {
    throw new ContentRepositoryContractError(
      "Projection manifest entityCount does not match collection counts"
    );
  }

  return deepFreeze({
    projectionFormat: "bit-mesra-mobile-snapshot-projection",
    projectionVersion: 2,
    compressionFormat: "gzip-base64-v1",
    sourceSnapshotSha256: value.sourceSnapshotSha256,
    sourceSnapshotBytes: value.sourceSnapshotBytes,
    projectedCollectionBytes: value.projectedCollectionBytes,
    compressedCollectionBytes: value.compressedCollectionBytes,
    encodedCollectionBytes: value.encodedCollectionBytes,
    searchIndexBytes: value.searchIndexBytes,
    compressedSearchIndexBytes: value.compressedSearchIndexBytes,
    encodedSearchIndexBytes: value.encodedSearchIndexBytes,
    searchIndexFile: value.searchIndexFile,
    entityCount: value.entityCount,
    encodedEntityCount: value.encodedEntityCount,
    sanitizedSessionIdentifierCount: value.sanitizedSessionIdentifierCount,
    collectionCounts,
    collectionFiles,
    maxCollectionChunkBytes: value.maxCollectionChunkBytes,
    sourceEvidence: {
      runId: value.sourceEvidence.runId,
      evidenceManifestSha256: value.sourceEvidence.evidenceManifestSha256,
      evidenceLabel:
        typeof value.sourceEvidence.evidenceLabel === "string"
          ? value.sourceEvidence.evidenceLabel
          : undefined,
    },
  });
}

function reconstructProjectedSections(
  record: Record<string, unknown>
): Record<string, unknown> {
  if (record._mobileSectionEncoding === undefined) {
    return record;
  }
  if (record._mobileSectionEncoding !== "body-slices-v1") {
    throw new ContentRepositoryContractError(
      "Unknown mobile section encoding"
    );
  }

  const bodyHtml = record.bodyHtml;
  const encodedSections = record.contentSections;
  if (typeof bodyHtml !== "string" || !Array.isArray(encodedSections)) {
    throw new ContentRepositoryContractError(
      "Encoded mobile entity lacks bodyHtml/contentSections"
    );
  }

  let encodedLength = 0;
  for (const [index, section] of encodedSections.entries()) {
    if (!isRecord(section)) {
      throw new ContentRepositoryContractError(
        `Encoded content section ${index} is not an object`
      );
    }
    const bodyLength = section._bodyUtf16Length;
    if (
      typeof bodyLength !== "number" ||
      !Number.isInteger(bodyLength) ||
      bodyLength < 0
    ) {
      throw new ContentRepositoryContractError(
        `Encoded content section ${index} has invalid length`
      );
    }
    encodedLength += bodyLength;
    if (encodedLength > bodyHtml.length) {
      throw new ContentRepositoryContractError(
        `Encoded content section ${index} exceeds bodyHtml length`
      );
    }
  }
  if (encodedLength !== bodyHtml.length) {
    throw new ContentRepositoryContractError(
      "Encoded content sections do not reconstruct the full bodyHtml"
    );
  }

  const publicFields = { ...record };
  delete publicFields._mobileSectionEncoding;
  delete publicFields.contentSections;

  let restoredSections:
    | readonly Readonly<Record<string, unknown>>[]
    | undefined;

  Object.defineProperty(publicFields, "contentSections", {
    enumerable: true,
    configurable: false,
    get() {
      if (!restoredSections) {
        let cursor = 0;
        restoredSections = Object.freeze(
          encodedSections.map((section) => {
            const typedSection = section as Record<string, unknown>;
            const bodyLength = typedSection._bodyUtf16Length as number;
            const next = cursor + bodyLength;
            const metadata = { ...typedSection };
            delete metadata._bodyUtf16Length;
            const restored = Object.freeze({
              ...metadata,
              bodyHtml: bodyHtml.slice(cursor, next),
            });
            cursor = next;
            return restored;
          })
        );
      }
      return restoredSections;
    },
  });

  return publicFields;
}

function validateProjectedEntity(
  raw: unknown,
  collection: ContentCollectionName
): PublicContentEntity {
  if (!isRecord(raw)) {
    throw new ContentRepositoryContractError(
      `Real snapshot item in ${collection} is not an object`
    );
  }

  const restored = reconstructProjectedSections(raw);
  const expectedType = COLLECTION_ENTITY_TYPE_MAP[collection];

  if (
    restored.entityType !== expectedType ||
    typeof restored.id !== "string" ||
    !restored.id ||
    typeof restored.slug !== "string" ||
    typeof restored.title !== "string" ||
    !Array.isArray(restored.provenance) ||
    restored.provenance.length === 0 ||
    !Array.isArray(restored.tags) ||
    !Array.isArray(restored.audienceIds)
  ) {
    throw new ContentRepositoryContractError(
      `Real snapshot item in ${collection} violates the mobile entity contract`
    );
  }

  for (const provenance of restored.provenance) {
    if (
      !isRecord(provenance) ||
      typeof provenance.sourceUrl !== "string" ||
      typeof provenance.sourceSha256 !== "string" ||
      !SHA256_HEX_REGEX.test(provenance.sourceSha256)
    ) {
      throw new ContentRepositoryContractError(
        `Entity ${restored.id} has invalid provenance`
      );
    }
  }

  return Object.freeze(restored) as unknown as PublicContentEntity;
}

function validateSearchDocuments(value: unknown): readonly ContentSearchDocument[] {
  if (!Array.isArray(value)) {
    throw new ContentRepositoryContractError(
      "Real snapshot search index must be an array"
    );
  }

  const seen = new Set<string>();
  return deepFreeze(
    value.map((item, index) => {
      if (
        !isRecord(item) ||
        typeof item.id !== "string" ||
        !item.id ||
        typeof item.entityType !== "string" ||
        !Object.values(COLLECTION_ENTITY_TYPE_MAP).includes(
          item.entityType as PublicContentEntity["entityType"]
        ) ||
        typeof item.title !== "string" ||
        typeof item.searchText !== "string" ||
        (item.summary !== undefined && typeof item.summary !== "string") ||
        (item.sourcePath !== undefined && typeof item.sourcePath !== "string") ||
        (item.sourceUrl !== undefined && typeof item.sourceUrl !== "string")
      ) {
        throw new ContentRepositoryContractError(
          `Search document ${index} is malformed`
        );
      }
      if (seen.has(item.id)) {
        throw new ContentRepositoryContractError(
          `Duplicate search document id: ${item.id}`
        );
      }
      seen.add(item.id);
      return {
        id: item.id,
        entityType: item.entityType as PublicContentEntity["entityType"],
        title: item.title,
        summary:
          typeof item.summary === "string" ? item.summary : undefined,
        sourcePath:
          typeof item.sourcePath === "string" ? item.sourcePath : undefined,
        sourceUrl:
          typeof item.sourceUrl === "string" ? item.sourceUrl : undefined,
        searchText: item.searchText,
      };
    })
  );
}

export class RealSnapshotContentRepository
  implements MobileContentRepository
{
  private readonly metadata: SnapshotMetadata;
  private readonly manifest: MobileSnapshotProjectionManifest;
  private readonly collectionCache = new Map<
    ContentCollectionName,
    readonly PublicContentEntity[]
  >();
  private readonly idMaps = new Map<
    ContentCollectionName,
    ReadonlyMap<string, PublicContentEntity>
  >();
  private readonly slugMaps = new Map<
    ContentCollectionName,
    ReadonlyMap<string, PublicContentEntity>
  >();
  private readonly globalIdOwners = new Map<string, ContentCollectionName>();
  private searchDocumentsCache?: readonly ContentSearchDocument[];
  private allEntitiesCache?: readonly PublicContentEntity[];

  constructor() {
    this.metadata = validateMetadata(metadataJson);
    this.manifest = validateManifest(manifestJson);

    if (
      this.manifest.entityCount !== 3883 ||
      this.manifest.sourceSnapshotSha256 !==
        "77ddf8792d68ed1ca78460fbb88b3bbdac66b73ec4eef551a9504f36f78d574b"
    ) {
      throw new ContentRepositoryContractError(
        "Bundled real snapshot does not match the reviewed MOB-010 source projection"
      );
    }

    if (
      this.manifest.sourceEvidence.runId !== this.metadata.sourceEvidence.runId ||
      this.manifest.sourceEvidence.evidenceManifestSha256 !==
        this.metadata.sourceEvidence.evidenceManifestSha256
    ) {
      throw new ContentRepositoryContractError(
        "Projection manifest and snapshot metadata reference different source evidence"
      );
    }
  }

  getSnapshotMetadata(): SnapshotMetadata {
    return this.metadata;
  }

  getProjectionManifest(): MobileSnapshotProjectionManifest {
    return this.manifest;
  }

  private loadCollection(
    collection: ContentCollectionName
  ): readonly PublicContentEntity[] {
    const cached = this.collectionCache.get(collection);
    if (cached) return cached;

    const raw = REAL_SNAPSHOT_COLLECTION_COMPRESSED_LOADERS[collection]()
      .flatMap((payload, index) =>
        parseCompressedJsonArray(
          payload,
          collection + " compressed chunk " + String(index)
        )
      );
    if (raw.length !== this.manifest.collectionCounts[collection]) {
      throw new ContentRepositoryContractError(
        `Projected collection ${collection} count does not match manifest`
      );
    }

    const ids = new Map<string, PublicContentEntity>();
    const slugs = new Map<string, PublicContentEntity>();
    const entities = raw.map((item) =>
      validateProjectedEntity(item, collection)
    );

    for (const entity of entities) {
      const existingOwner = this.globalIdOwners.get(entity.id);
      if (existingOwner && existingOwner !== collection) {
        throw new ContentRepositoryContractError(
          `Duplicate entity id across projected collections: ${entity.id}`
        );
      }
      if (ids.has(entity.id)) {
        throw new ContentRepositoryContractError(
          `Duplicate entity id in projected collection: ${entity.id}`
        );
      }
      this.globalIdOwners.set(entity.id, collection);
      ids.set(entity.id, entity);
      if (entity.slug) slugs.set(entity.slug, entity);
    }

    const frozen = Object.freeze(entities);
    this.collectionCache.set(collection, frozen);
    this.idMaps.set(collection, ids);
    this.slugMaps.set(collection, slugs);
    return frozen;
  }

  list<K extends ContentCollectionName>(
    collection: K
  ): readonly CollectionEntityMap[K][] {
    return this.loadCollection(collection) as readonly CollectionEntityMap[K][];
  }

  getById<K extends ContentCollectionName>(
    collection: K,
    id: string
  ): CollectionEntityMap[K] | undefined {
    this.loadCollection(collection);
    return this.idMaps.get(collection)?.get(id) as
      | CollectionEntityMap[K]
      | undefined;
  }

  getBySlug<K extends ContentCollectionName>(
    collection: K,
    slug: string
  ): CollectionEntityMap[K] | undefined {
    this.loadCollection(collection);
    return this.slugMaps.get(collection)?.get(slug) as
      | CollectionEntityMap[K]
      | undefined;
  }

  getAllEntities(): readonly PublicContentEntity[] {
    if (!this.allEntitiesCache) {
      this.allEntitiesCache = Object.freeze(
        CONTENT_COLLECTION_NAMES.flatMap((collection) =>
          this.loadCollection(collection)
        )
      );
    }
    return this.allEntitiesCache;
  }

  getSearchDocuments(): readonly ContentSearchDocument[] {
    if (!this.searchDocumentsCache) {
      const documents = validateSearchDocuments(
        parseCompressedJsonArray(
          loadRealSnapshotSearchCompressed(),
          "real snapshot search index"
        )
      );
      if (documents.length !== this.manifest.entityCount) {
        throw new ContentRepositoryContractError(
          "Projected search index count does not match manifest"
        );
      }
      this.searchDocumentsCache = documents;
    }
    return this.searchDocumentsCache;
  }
}

let defaultRepository: RealSnapshotContentRepository | undefined;

export function createRealSnapshotRepository(): MobileContentRepository {
  return new RealSnapshotContentRepository();
}

export function createDefaultContentRepository(): MobileContentRepository {
  defaultRepository ??= new RealSnapshotContentRepository();
  return defaultRepository;
}

export function getBundledProjectionManifest(): MobileSnapshotProjectionManifest {
  return validateManifest(manifestJson);
}

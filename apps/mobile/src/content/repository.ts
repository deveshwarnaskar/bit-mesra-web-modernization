import type {
  AchievementEntity,
  CampusEntity,
  DepartmentEntity,
  DocumentEntity,
  EventEntity,
  GenericPageEntity,
  NewsEntity,
  NoticeEntity,
  NormalizedSnapshotV2,
  PersonEntity,
  ProgramEntity,
  PublicationEntity,
  PublicContentEntity,
  SnapshotCompatibility,
  SnapshotGenerator,
  SnapshotKind,
  SnapshotSourceEvidence,
} from "./contracts";

export const CONTENT_COLLECTION_NAMES = [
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
] as const;

export type ContentCollectionName = (typeof CONTENT_COLLECTION_NAMES)[number];

export interface CollectionEntityMap {
  campuses: CampusEntity;
  departments: DepartmentEntity;
  programs: ProgramEntity;
  people: PersonEntity;
  notices: NoticeEntity;
  events: EventEntity;
  news: NewsEntity;
  achievements: AchievementEntity;
  publications: PublicationEntity;
  documents: DocumentEntity;
  genericPages: GenericPageEntity;
}

export const COLLECTION_ENTITY_TYPE_MAP: Record<ContentCollectionName, PublicContentEntity["entityType"]> = {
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
  genericPages: "generic-page",
};

export interface SnapshotMetadata {
  readonly snapshotKind: SnapshotKind;
  readonly snapshotVersion: number;
  readonly schemaVersion: 2;
  readonly generatedAt: string;
  readonly generator: SnapshotGenerator;
  readonly sourceEvidence: SnapshotSourceEvidence;
  readonly compatibility: SnapshotCompatibility;
}

export interface ContentSearchDocument {
  readonly id: string;
  readonly entityType: PublicContentEntity["entityType"];
  readonly title: string;
  readonly summary?: string;
  readonly sourcePath?: string;
  readonly sourceUrl?: string;
  readonly searchText: string;
}

export interface MobileContentRepository {
  getSnapshotMetadata(): SnapshotMetadata;
  list<K extends ContentCollectionName>(collection: K): readonly CollectionEntityMap[K][];
  getById<K extends ContentCollectionName>(collection: K, id: string): CollectionEntityMap[K] | undefined;
  getBySlug<K extends ContentCollectionName>(collection: K, slug: string): CollectionEntityMap[K] | undefined;
  getAllEntities(): readonly PublicContentEntity[];
  getSearchDocuments(): readonly ContentSearchDocument[];
}

export class ContentRepositoryContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ContentRepositoryContractError";
  }
}

function deepFreeze<T>(obj: T): T {
  if (obj === null || typeof obj !== "object") {
    return obj;
  }
  Object.freeze(obj);
  for (const prop of Object.getOwnPropertyNames(obj)) {
    const val = (obj as Record<string, unknown>)[prop];
    if (val !== null && typeof val === "object" && !Object.isFrozen(val)) {
      deepFreeze(val);
    }
  }
  return obj;
}

const SHA256_HEX_REGEX = /^[0-9a-fA-F]{64}$/;

export function validateSnapshotV2(snapshot: unknown): NormalizedSnapshotV2 {
  if (!snapshot || typeof snapshot !== "object") {
    throw new ContentRepositoryContractError("Invalid snapshot: payload must be a non-null object");
  }

  const s = snapshot as Partial<NormalizedSnapshotV2>;

  if (s.snapshotKind !== "bit-mesra-public-content-snapshot") {
    throw new ContentRepositoryContractError(
      `Invalid snapshotKind: expected "bit-mesra-public-content-snapshot", got "${String(s.snapshotKind)}"`
    );
  }

  if (typeof s.snapshotVersion !== "number" || !Number.isInteger(s.snapshotVersion) || s.snapshotVersion < 1) {
    throw new ContentRepositoryContractError(
      `Invalid snapshotVersion: expected positive integer, got ${String(s.snapshotVersion)}`
    );
  }

  if (s.schemaVersion !== 2) {
    throw new ContentRepositoryContractError(
      `Invalid schemaVersion: expected 2, got ${String(s.schemaVersion)}`
    );
  }

  if (typeof s.generatedAt !== "string" || s.generatedAt.trim().length === 0) {
    throw new ContentRepositoryContractError("Invalid generatedAt: expected non-empty ISO date string");
  }

  if (
    !s.generator ||
    typeof s.generator !== "object" ||
    typeof s.generator.id !== "string" ||
    s.generator.id.trim().length === 0 ||
    typeof s.generator.version !== "string" ||
    s.generator.version.trim().length === 0
  ) {
    throw new ContentRepositoryContractError("Invalid generator: expected object with id and version strings");
  }

  if (
    !s.sourceEvidence ||
    typeof s.sourceEvidence !== "object" ||
    typeof s.sourceEvidence.runId !== "string" ||
    s.sourceEvidence.runId.trim().length === 0
  ) {
    throw new ContentRepositoryContractError("Invalid sourceEvidence: expected object with non-empty runId");
  }

  if (!s.compatibility || typeof s.compatibility !== "object") {
    throw new ContentRepositoryContractError("Invalid compatibility: missing compatibility object");
  }

  const { contractVersion, minimumReaderContractVersion, snapshotSchemaVersion, minimumReaderSnapshotSchemaVersion } =
    s.compatibility;

  if (
    contractVersion !== 1 ||
    minimumReaderContractVersion !== 1 ||
    snapshotSchemaVersion !== 2 ||
    minimumReaderSnapshotSchemaVersion !== 2
  ) {
    throw new ContentRepositoryContractError("Invalid compatibility literals");
  }

  if (!s.entities || typeof s.entities !== "object") {
    throw new ContentRepositoryContractError("Invalid entities: missing entities object");
  }

  const entitiesObj = (s.entities as unknown) as Record<string, unknown>;
  const entityKeys = Object.keys(entitiesObj);

  if (entityKeys.length !== CONTENT_COLLECTION_NAMES.length) {
    throw new ContentRepositoryContractError(
      `Invalid entities: expected exactly 11 canonical collection keys, got ${entityKeys.length}`
    );
  }

  for (const col of CONTENT_COLLECTION_NAMES) {
    if (!Array.isArray(entitiesObj[col])) {
      throw new ContentRepositoryContractError(`Missing or non-array collection: "${col}"`);
    }
  }

  const seenIds = new Set<string>();

  for (const col of CONTENT_COLLECTION_NAMES) {
    const expectedType = COLLECTION_ENTITY_TYPE_MAP[col];
    const items = entitiesObj[col] as readonly PublicContentEntity[];

    for (const item of items) {
      if (!item || typeof item !== "object") {
        throw new ContentRepositoryContractError(`Invalid item in collection "${col}"`);
      }

      if (item.entityType !== expectedType) {
        throw new ContentRepositoryContractError(
          `Invalid entityType in collection "${col}": expected "${expectedType}", got "${String(item.entityType)}"`
        );
      }

      if (!item.id || typeof item.id !== "string") {
        throw new ContentRepositoryContractError(`Missing or invalid entity id in collection "${col}"`);
      }

      if (seenIds.has(item.id)) {
        throw new ContentRepositoryContractError(`Duplicate entity id across collections: "${item.id}"`);
      }
      seenIds.add(item.id);

      if (!Array.isArray(item.provenance) || item.provenance.length === 0) {
        throw new ContentRepositoryContractError(
          `Entity "${item.id}" in collection "${col}" must have non-empty provenance`
        );
      }

      for (const prov of item.provenance) {
        if (!prov || typeof prov !== "object") {
          throw new ContentRepositoryContractError(`Entity "${item.id}" has invalid provenance entry`);
        }
        if (!prov.sourceSha256 || !SHA256_HEX_REGEX.test(prov.sourceSha256)) {
          throw new ContentRepositoryContractError(
            `Entity "${item.id}" has malformed sourceSha256: "${String(prov.sourceSha256)}"`
          );
        }
      }
    }
  }

  return snapshot as NormalizedSnapshotV2;
}

export class FixtureContentRepository implements MobileContentRepository {
  private readonly metadata: SnapshotMetadata;
  private readonly collections: {
    readonly [K in ContentCollectionName]: readonly CollectionEntityMap[K][];
  };
  private readonly allEntitiesList: readonly PublicContentEntity[];
  private readonly searchDocuments: readonly ContentSearchDocument[];
  private readonly idMap: Map<string, { collection: ContentCollectionName; entity: PublicContentEntity }>;
  private readonly slugMap: Map<string, { collection: ContentCollectionName; entity: PublicContentEntity }>;

  constructor(rawSnapshot: NormalizedSnapshotV2) {
    const validated = validateSnapshotV2(rawSnapshot);
    const frozen = deepFreeze(JSON.parse(JSON.stringify(validated))) as NormalizedSnapshotV2;

    this.metadata = deepFreeze({
      snapshotKind: frozen.snapshotKind,
      snapshotVersion: frozen.snapshotVersion,
      schemaVersion: frozen.schemaVersion,
      generatedAt: frozen.generatedAt,
      generator: frozen.generator,
      sourceEvidence: frozen.sourceEvidence,
      compatibility: frozen.compatibility,
    });

    const collectionsAcc = {
      campuses: frozen.entities.campuses,
      departments: frozen.entities.departments,
      programs: frozen.entities.programs,
      people: frozen.entities.people,
      notices: frozen.entities.notices,
      events: frozen.entities.events,
      news: frozen.entities.news,
      achievements: frozen.entities.achievements,
      publications: frozen.entities.publications,
      documents: frozen.entities.documents,
      genericPages: frozen.entities.genericPages,
    };

    const allList: PublicContentEntity[] = [];
    this.idMap = new Map();
    this.slugMap = new Map();

    for (const col of CONTENT_COLLECTION_NAMES) {
      const items = collectionsAcc[col] as readonly PublicContentEntity[];
      for (const item of items) {
        allList.push(item);
        this.idMap.set(item.id, { collection: col, entity: item });
        if (item.slug) {
          const slugKey = `${col}:${item.slug}`;
          this.slugMap.set(slugKey, { collection: col, entity: item });
        }
      }
    }

    this.collections = deepFreeze(collectionsAcc);
    this.allEntitiesList = deepFreeze(allList);
    this.searchDocuments = deepFreeze(
      allList.map((entity) => ({
        id: entity.id,
        entityType: entity.entityType,
        title: entity.title,
        summary: entity.summary,
        sourcePath:
          entity.entityType === "generic-page" ? entity.sourcePath : undefined,
        sourceUrl: entity.provenance[0]?.sourceUrl,
        searchText: JSON.stringify(entity),
      }))
    );
  }

  getSnapshotMetadata(): SnapshotMetadata {
    return this.metadata;
  }

  list<K extends ContentCollectionName>(collection: K): readonly CollectionEntityMap[K][] {
    return this.collections[collection] || [];
  }

  getById<K extends ContentCollectionName>(collection: K, id: string): CollectionEntityMap[K] | undefined {
    const record = this.idMap.get(id);
    if (record && record.collection === collection) {
      return record.entity as CollectionEntityMap[K];
    }
    return undefined;
  }

  getBySlug<K extends ContentCollectionName>(collection: K, slug: string): CollectionEntityMap[K] | undefined {
    const record = this.slugMap.get(`${collection}:${slug}`);
    if (record) {
      return record.entity as CollectionEntityMap[K];
    }
    return undefined;
  }

  getAllEntities(): readonly PublicContentEntity[] {
    return this.allEntitiesList;
  }

  getSearchDocuments(): readonly ContentSearchDocument[] {
    return this.searchDocuments;
  }
}

export function createFixtureContentRepository(
  snapshot: NormalizedSnapshotV2
): MobileContentRepository {
  return new FixtureContentRepository(snapshot);
}

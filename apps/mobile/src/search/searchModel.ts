import type { PublicContentEntity } from "../content/contracts";
import type { MobileContentRepository } from "../content/repository";
import type { ApprovedPublicRoutePath } from "../navigation/publicRoutes";

export type SearchEntityType = PublicContentEntity["entityType"];

export interface SearchResult {
  readonly id: string;
  readonly entityType: SearchEntityType;
  readonly title: string;
  readonly summary?: string;
  readonly route: ApprovedPublicRoutePath;
  readonly sourceUrl?: string;
  readonly score: number;
}

export interface SearchOptions {
  readonly entityTypes?: readonly SearchEntityType[];
  readonly limit?: number;
}

const ROUTE_BY_ENTITY_TYPE: Readonly<Record<SearchEntityType, ApprovedPublicRoutePath>> = {
  campus: "/campuses",
  department: "/academics",
  program: "/academics",
  person: "/directory",
  notice: "/notices",
  event: "/news-events",
  news: "/news-events",
  achievement: "/research",
  publication: "/research",
  document: "/notices",
  "generic-page": "/search",
};

const APPROVED_ENTITY_PAGE_PATHS: readonly ApprovedPublicRoutePath[] = [
  "/",
  "/about",
  "/admissions",
  "/academics",
  "/research",
  "/campus-life",
  "/placements",
  "/news-events",
  "/campuses",
  "/notices",
  "/search",
  "/directory",
];

function stripHtml(value: string | undefined): string {
  return (value ?? "").replace(/<[^>]*>/g, " ");
}

function normalize(value: string): string {
  return value.normalize("NFKC").toLocaleLowerCase().replace(/\s+/g, " ").trim();
}

function entitySpecificText(entity: PublicContentEntity): string {
  switch (entity.entityType) {
    case "campus":
      return [
        entity.code,
        entity.locationLabel,
        entity.address,
        entity.city,
        entity.state,
        entity.pincode,
      ].filter(Boolean).join(" ");
    case "department":
      return [entity.code, entity.location].filter(Boolean).join(" ");
    case "program":
      return [
        entity.programCode,
        entity.degreeLevel,
        entity.duration,
        entity.intake?.toString(),
      ].filter(Boolean).join(" ");
    case "person":
      return [
        entity.designation,
        entity.role,
        entity.qualifications,
        entity.workExperience,
        entity.officeAddress,
        ...(entity.researchAreas ?? []),
      ].filter(Boolean).join(" ");
    case "notice":
      return [entity.noticeNumber, entity.sourceDateLabel, entity.publishedAt]
        .filter(Boolean).join(" ");
    case "event":
      return [entity.startsAt, entity.endsAt, entity.locationLabel, entity.location]
        .filter(Boolean).join(" ");
    case "news":
      return [entity.publishedAt, entity.sourceDateLabel].filter(Boolean).join(" ");
    case "achievement":
      return [entity.sourceDateLabel].filter(Boolean).join(" ");
    case "publication":
      return [
        entity.citationText,
        entity.authorsText,
        entity.yearLabel,
        entity.categoryLabel,
      ].filter(Boolean).join(" ");
    case "document":
      return [
        entity.filename,
        entity.mimeType,
        entity.publishedDate,
        entity.originalUrl,
      ].filter(Boolean).join(" ");
    case "generic-page":
      return [
        entity.plainText,
        entity.routeFamily,
        entity.sourcePath,
        entity.categoryLabel,
      ].filter(Boolean).join(" ");
  }
}

function scoreEntity(entity: PublicContentEntity, query: string): number {
  const normalizedQuery = normalize(query);
  if (!normalizedQuery) return 0;

  const title = normalize(entity.title);
  const summary = normalize(entity.summary ?? "");
  const extra = normalize([
    entity.slug,
    entity.tags.join(" "),
    entity.audienceIds.join(" "),
    stripHtml(entity.bodyHtml),
    entitySpecificText(entity),
  ].join(" "));
  const haystack = title + " " + summary + " " + extra;
  const tokens = normalizedQuery.split(" ").filter(Boolean);

  if (!tokens.every((token) => haystack.includes(token))) return 0;

  let score = 1;
  if (title === normalizedQuery) score += 40;
  if (title.startsWith(normalizedQuery)) score += 20;
  if (title.includes(normalizedQuery)) score += 12;
  if (summary.includes(normalizedQuery)) score += 6;
  if (extra.includes(normalizedQuery)) score += 3;

  for (const token of tokens) {
    if (title.includes(token)) score += 4;
    else if (summary.includes(token)) score += 2;
    else score += 1;
  }

  return score;
}

export function routeForEntity(entity: PublicContentEntity): ApprovedPublicRoutePath {
  if (entity.entityType === "generic-page" && entity.sourcePath) {
    const known = entity.sourcePath as ApprovedPublicRoutePath;
    if (APPROVED_ENTITY_PAGE_PATHS.includes(known)) return known;
  }
  return ROUTE_BY_ENTITY_TYPE[entity.entityType];
}

export function searchRepository(
  repository: MobileContentRepository,
  query: string,
  options: SearchOptions = {}
): readonly SearchResult[] {
  const normalizedQuery = normalize(query);
  if (!normalizedQuery) return [];

  const allowedTypes = options.entityTypes
    ? new Set<SearchEntityType>(options.entityTypes)
    : null;
  const limit = Math.max(1, Math.min(options.limit ?? 40, 100));

  return repository.getAllEntities()
    .filter((entity) => !allowedTypes || allowedTypes.has(entity.entityType))
    .map((entity) => ({ entity, score: scoreEntity(entity, normalizedQuery) }))
    .filter((item) => item.score > 0)
    .sort((a, b) =>
      b.score - a.score ||
      a.entity.title.localeCompare(b.entity.title) ||
      a.entity.id.localeCompare(b.entity.id)
    )
    .slice(0, limit)
    .map(({ entity, score }) => ({
      id: entity.id,
      entityType: entity.entityType,
      title: entity.title,
      summary: entity.summary,
      route: routeForEntity(entity),
      sourceUrl: entity.provenance[0]?.sourceUrl,
      score,
    }));
}

export class BoundedSearchCache {
  private readonly entries = new Map<string, readonly SearchResult[]>();

  constructor(private readonly maxEntries = 24) {
    if (!Number.isInteger(maxEntries) || maxEntries < 1 || maxEntries > 100) {
      throw new Error("maxEntries must be an integer between 1 and 100");
    }
  }

  get(key: string): readonly SearchResult[] | undefined {
    const value = this.entries.get(key);
    if (!value) return undefined;
    this.entries.delete(key);
    this.entries.set(key, value);
    return value;
  }

  set(key: string, value: readonly SearchResult[]): void {
    this.entries.delete(key);
    this.entries.set(key, Object.freeze([...value]));
    while (this.entries.size > this.maxEntries) {
      const oldest = this.entries.keys().next().value as string | undefined;
      if (!oldest) break;
      this.entries.delete(oldest);
    }
  }

  get size(): number {
    return this.entries.size;
  }
}

export function cachedSearch(
  cache: BoundedSearchCache,
  repository: MobileContentRepository,
  query: string,
  options: SearchOptions = {}
): readonly SearchResult[] {
  const typesKey = [...(options.entityTypes ?? [])].sort().join(",");
  const key = normalize(query) + "|" + typesKey + "|" + String(options.limit ?? 40);
  const cached = cache.get(key);
  if (cached) return cached;
  const results = searchRepository(repository, query, options);
  cache.set(key, results);
  return results;
}

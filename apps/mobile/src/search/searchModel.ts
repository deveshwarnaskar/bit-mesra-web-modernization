import type { PublicContentEntity } from "../content/contracts";
import type {
  ContentSearchDocument,
  MobileContentRepository,
} from "../content/repository";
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

const ROUTE_BY_ENTITY_TYPE: Readonly<
  Record<SearchEntityType, ApprovedPublicRoutePath>
> = {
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

const LEGACY_CAMPUS_ROOTS = new Set([
  "/1",
  "/4",
  "/5",
  "/7",
  "/8",
  "/10",
  "/12",
]);

function normalize(value: string): string {
  return value.normalize("NFKC").toLocaleLowerCase().replace(/\s+/g, " ").trim();
}

function routeForSearchDocument(
  document: ContentSearchDocument
): ApprovedPublicRoutePath {
  if (document.entityType !== "generic-page") {
    return ROUTE_BY_ENTITY_TYPE[document.entityType];
  }

  const sourcePath = document.sourcePath;
  if (!sourcePath) return "/search";

  const exact = sourcePath as ApprovedPublicRoutePath;
  if (APPROVED_ENTITY_PAGE_PATHS.includes(exact)) return exact;

  if (
    sourcePath === "/content/1/233" ||
    sourcePath.startsWith("/campus-life/")
  ) {
    return "/campus-life";
  }

  if (
    sourcePath === "/content/4/116" ||
    sourcePath.startsWith("/placement")
  ) {
    return "/placements";
  }

  if (sourcePath.startsWith("/admission")) {
    return "/admissions";
  }

  if (LEGACY_CAMPUS_ROOTS.has(sourcePath)) {
    return "/campuses";
  }

  return "/search";
}

function scoreDocument(
  document: ContentSearchDocument,
  query: string
): number {
  const normalizedQuery = normalize(query);
  if (!normalizedQuery) return 0;

  const title = normalize(document.title);
  const summary = normalize(document.summary ?? "");
  const extra = normalize(document.searchText);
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

export function routeForEntity(
  entity: PublicContentEntity
): ApprovedPublicRoutePath {
  return routeForSearchDocument({
    id: entity.id,
    entityType: entity.entityType,
    title: entity.title,
    summary: entity.summary,
    sourcePath:
      entity.entityType === "generic-page" ? entity.sourcePath : undefined,
    sourceUrl: entity.provenance[0]?.sourceUrl,
    searchText: "",
  });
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

  return repository
    .getSearchDocuments()
    .filter(
      (document) =>
        !allowedTypes || allowedTypes.has(document.entityType)
    )
    .map((document) => ({
      document,
      score: scoreDocument(document, normalizedQuery),
    }))
    .filter((item) => item.score > 0)
    .sort(
      (a, b) =>
        b.score - a.score ||
        a.document.title.localeCompare(b.document.title) ||
        a.document.id.localeCompare(b.document.id)
    )
    .slice(0, limit)
    .map(({ document, score }) => ({
      id: document.id,
      entityType: document.entityType,
      title: document.title,
      summary: document.summary,
      route: routeForSearchDocument(document),
      sourceUrl: document.sourceUrl,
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
  const key =
    normalize(query) + "|" + typesKey + "|" + String(options.limit ?? 40);
  const cached = cache.get(key);
  if (cached) return cached;
  const results = searchRepository(repository, query, options);
  cache.set(key, results);
  return results;
}

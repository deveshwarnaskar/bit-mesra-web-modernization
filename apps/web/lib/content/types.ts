/**
 * Verification state of an extracted entity or source document.
 */
export type VerificationState =
  | "automatic"
  | "human-reviewed"
  | "bit-verified";

/**
 * Audit provenance linking an entity back to source HTML / crawl evidence.
 */
export interface SourceProvenance {
  readonly sourceUrl: string;
  readonly sourceSnapshotId: string;
  readonly sourceSha256: string;
  readonly extractedAt: string;
  readonly extractorId: string;
  readonly extractorVersion: string;
  readonly verification: VerificationState;
}

/**
 * Lifecycle status of public content in the repository.
 */
export type ContentStatus =
  | "current"
  | "archive"
  | "review";

/**
 * Base properties shared by all repository-managed institutional entities.
 */
export interface BaseEntity {
  readonly id: string;
  readonly slug: string;
  readonly entityType: string;
  readonly title: string;
  readonly summary?: string;
  readonly bodyHtml?: string;
  readonly provenance: readonly SourceProvenance[];
  readonly status: ContentStatus;
  readonly tags: readonly string[];
  readonly audienceIds: readonly string[];
}

/**
 * Top-level prototype site presentation settings.
 */
export interface SiteSettings {
  readonly siteName: string;
  readonly prototypeLabel: string;
}

/**
 * Institutional campus entity.
 */
export interface Campus extends BaseEntity {
  readonly entityType: "campus";
}

/**
 * Academic department entity.
 */
export interface Department extends BaseEntity {
  readonly entityType: "department";
  readonly campusIds: readonly string[];
}

/**
 * Ordered source-backed content section shared by normalized programme content.
 */
export interface ContentSection {
  readonly heading?: string;
  readonly anchor?: string;
  readonly sourceLabel?: string;
  readonly bodyHtml: string;
  readonly order?: number;
}

/**
 * Public source link preserved from normalized content.
 */
export type SourceLinkKind =
  | "internal"
  | "external"
  | "document"
  | "asset"
  | "other";

export interface SourceLink {
  readonly url: string;
  readonly kind: SourceLinkKind;
  readonly label?: string;
  readonly text?: string;
  readonly title?: string;
  readonly mimeType?: string;
  readonly relatedEntityId?: string;
}

export type ProgramDegreeLevel =
  | "ug"
  | "pg"
  | "phd"
  | "diploma"
  | "integrated"
  | "certificate"
  | "other";

/**
 * Academic degree or non-degree programme entity.
 *
 * Optional facts mirror the shared v1 normalized-program contract so the web
 * template can move from fixtures to WEB-020's snapshot adapter without a
 * second presentation-type migration.
 */
export interface Program extends BaseEntity {
  readonly entityType: "program";
  readonly bodyHtml: string;
  readonly contentSections: readonly ContentSection[];
  readonly sourceLinks: readonly SourceLink[];
  readonly departmentIds: readonly string[];
  readonly campusIds?: readonly string[];
  readonly degreeLevel?: ProgramDegreeLevel;
  readonly duration?: string;
  readonly programCode?: string;
  readonly intake?: number;
  readonly objectivesHtml?: string;
  readonly outcomesHtml?: string;
}

/**
 * Institutional faculty or staff member entity.
 */
export interface Person extends BaseEntity {
  readonly entityType: "person";
  readonly departmentIds: readonly string[];
  readonly campusIds: readonly string[];
}

/**
 * Institutional notice or official circular entity.
 */
export interface Notice extends BaseEntity {
  readonly entityType: "notice";
  readonly publishedAt?: string;
  readonly documentIds: readonly string[];
  readonly departmentIds: readonly string[];
  readonly campusIds: readonly string[];
  readonly programIds: readonly string[];
}

/**
 * Institutional event, conference, or academic calendar item.
 */
export interface Event extends BaseEntity {
  readonly entityType: "event";
  readonly startsAt?: string;
  readonly endsAt?: string;
}

/**
 * Public institutional document or media attachment entity.
 */
export interface Document extends BaseEntity {
  readonly entityType: "document";
  readonly originalUrl: string;
  readonly mimeType?: string;
  readonly byteSize?: number;
  readonly publishedDate?: string;
  readonly relatedEntityIds: readonly string[];
  readonly sourcePageUrls: readonly string[];
  readonly archiveStatus: "current" | "archive" | "review";
}

/**
 * Minimal filter criteria for person/faculty queries.
 */
export interface PeopleFilters {
  readonly departmentId?: string;
  readonly campusId?: string;
}

/**
 * Minimal filter criteria for notice queries.
 */
export interface NoticeFilters {
  readonly departmentId?: string;
  readonly campusId?: string;
  readonly status?: ContentStatus;
}

/**
 * Minimal filter criteria for event queries.
 */
export interface EventFilters {
  readonly status?: ContentStatus;
}

/**
 * Minimal filter criteria for document queries.
 */
export interface DocumentFilters {
  readonly relatedEntityId?: string;
  readonly mimeType?: string;
  readonly status?: ContentStatus;
}

/**
 * Minimal contract for public search results.
 */
export interface SearchResult {
  readonly id: string;
  readonly entityType: string;
  readonly title: string;
  readonly href: string;
  readonly summary?: string;
}

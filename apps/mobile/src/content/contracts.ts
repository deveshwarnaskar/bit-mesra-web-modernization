export type VerificationState = "automatic" | "human-reviewed" | "bit-verified";
export type ContentStatus = "current" | "archive" | "review";
export type SourceLinkKind = "internal" | "external" | "document" | "asset" | "other";

export interface SourceProvenance {
  readonly sourceUrl: string;
  readonly sourceSnapshotId: string;
  readonly sourceSha256: string;
  readonly extractedAt: string;
  readonly extractorId: string;
  readonly extractorVersion: string;
  readonly verification: VerificationState;
}

export interface ContentSection {
  readonly bodyHtml: string;
  readonly heading?: string;
  readonly anchor?: string;
  readonly sourceLabel?: string;
  readonly order?: number;
}

export interface SourceLink {
  readonly url: string;
  readonly kind: SourceLinkKind;
  readonly label?: string;
  readonly text?: string;
  readonly title?: string;
  readonly mimeType?: string;
  readonly relatedEntityId?: string;
}

export interface BreadcrumbItem {
  readonly label: string;
  readonly url?: string;
  readonly rawHref?: string;
}

export interface ContentPayload {
  readonly bodyHtml: string;
  readonly contentSections?: readonly ContentSection[];
  readonly sourceLinks?: readonly SourceLink[];
}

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

export interface CampusEntity extends BaseEntity {
  readonly entityType: "campus";
  readonly bodyHtml: string;
  readonly contentSections: readonly ContentSection[];
  readonly sourceLinks: readonly SourceLink[];
  readonly content?: ContentPayload;
  readonly departmentIds?: readonly string[];
  readonly programIds?: readonly string[];
  readonly noticeIds?: readonly string[];
  readonly code?: string;
  readonly locationLabel?: string;
  readonly address?: string;
  readonly city?: string;
  readonly state?: string;
  readonly pincode?: string;
  readonly contactEmail?: string;
  readonly contactPhone?: string;
  readonly websiteUrl?: string;
  readonly establishedYear?: number;
}

export interface DepartmentEntity extends BaseEntity {
  readonly entityType: "department";
  readonly bodyHtml: string;
  readonly contentSections: readonly ContentSection[];
  readonly sourceLinks: readonly SourceLink[];
  readonly content?: ContentPayload;
  readonly campusIds?: readonly string[];
  readonly programIds?: readonly string[];
  readonly personIds?: readonly string[];
  readonly noticeIds?: readonly string[];
  readonly code?: string;
  readonly headPersonId?: string;
  readonly contactEmail?: string;
  readonly contactPhone?: string;
  readonly location?: string;
}

export type ProgramDegreeLevel =
  | "ug"
  | "pg"
  | "phd"
  | "diploma"
  | "integrated"
  | "certificate"
  | "other";

export interface ProgramEntity extends BaseEntity {
  readonly entityType: "program";
  readonly bodyHtml: string;
  readonly contentSections: readonly ContentSection[];
  readonly sourceLinks: readonly SourceLink[];
  readonly content?: ContentPayload;
  readonly departmentIds?: readonly string[];
  readonly campusIds?: readonly string[];
  readonly degreeLevel?: ProgramDegreeLevel;
  readonly duration?: string;
  readonly programCode?: string;
  readonly intake?: number;
  readonly objectivesHtml?: string;
  readonly outcomesHtml?: string;
}

export interface PersonEntity extends BaseEntity {
  readonly entityType: "person";
  readonly bodyHtml: string;
  readonly contentSections: readonly ContentSection[];
  readonly sourceLinks: readonly SourceLink[];
  readonly content?: ContentPayload;
  readonly departmentIds?: readonly string[];
  readonly campusIds?: readonly string[];
  readonly designation?: string;
  readonly role?: string;
  readonly qualifications?: string;
  readonly joinedDate?: string;
  readonly workExperience?: string;
  readonly emailAddresses?: readonly string[];
  readonly phoneNumbers?: readonly string[];
  readonly researchAreas?: readonly string[];
  readonly profileImageUrl?: string;
  readonly officeAddress?: string;
}

export interface NoticeEntity extends BaseEntity {
  readonly entityType: "notice";
  readonly bodyHtml: string;
  readonly contentSections: readonly ContentSection[];
  readonly sourceLinks: readonly SourceLink[];
  readonly content?: ContentPayload;
  readonly documentIds?: readonly string[];
  readonly departmentIds?: readonly string[];
  readonly campusIds?: readonly string[];
  readonly programIds?: readonly string[];
  readonly publishedAt?: string;
  readonly sourceDateLabel?: string;
  readonly noticeNumber?: string;
}

export interface EventEntity extends BaseEntity {
  readonly entityType: "event";
  readonly bodyHtml: string;
  readonly contentSections: readonly ContentSection[];
  readonly sourceLinks: readonly SourceLink[];
  readonly content?: ContentPayload;
  readonly departmentIds?: readonly string[];
  readonly campusIds?: readonly string[];
  readonly documentIds?: readonly string[];
  readonly startsAt?: string;
  readonly endsAt?: string;
  readonly locationLabel?: string;
  readonly location?: string;
}

export interface NewsEntity extends BaseEntity {
  readonly entityType: "news";
  readonly bodyHtml: string;
  readonly contentSections: readonly ContentSection[];
  readonly sourceLinks: readonly SourceLink[];
  readonly content?: ContentPayload;
  readonly departmentIds?: readonly string[];
  readonly campusIds?: readonly string[];
  readonly programIds?: readonly string[];
  readonly documentIds?: readonly string[];
  readonly publishedAt?: string;
  readonly sourceDateLabel?: string;
}

export interface AchievementEntity extends BaseEntity {
  readonly entityType: "achievement";
  readonly bodyHtml: string;
  readonly contentSections: readonly ContentSection[];
  readonly sourceLinks: readonly SourceLink[];
  readonly content?: ContentPayload;
  readonly departmentIds?: readonly string[];
  readonly campusIds?: readonly string[];
  readonly documentIds?: readonly string[];
  readonly sourceDateLabel?: string;
}

export interface PublicationEntity extends BaseEntity {
  readonly entityType: "publication";
  readonly bodyHtml: string;
  readonly citationText: string;
  readonly contentSections: readonly ContentSection[];
  readonly sourceLinks: readonly SourceLink[];
  readonly content?: ContentPayload;
  readonly authorsText?: string;
  readonly yearLabel?: string;
  readonly categoryLabel?: string;
  readonly departmentIds?: readonly string[];
  readonly campusIds?: readonly string[];
  readonly documentIds?: readonly string[];
}

export interface DocumentEntity extends BaseEntity {
  readonly entityType: "document";
  readonly originalUrl: string;
  readonly bodyHtml?: string;
  readonly contentSections?: readonly ContentSection[];
  readonly sourceLinks?: readonly SourceLink[];
  readonly content?: ContentPayload;
  readonly relatedEntityIds?: readonly string[];
  readonly sourcePageUrls?: readonly string[];
  readonly archiveStatus?: ContentStatus;
  readonly mimeType?: string;
  readonly byteSize?: number;
  readonly publishedDate?: string;
  readonly filename?: string;
  readonly sha256?: string;
}

export interface GenericPageEntity extends BaseEntity {
  readonly entityType: "generic-page";
  readonly bodyHtml: string;
  readonly plainText: string;
  readonly contentSections: readonly ContentSection[];
  readonly sourceLinks: readonly SourceLink[];
  readonly breadcrumbs?: readonly BreadcrumbItem[];
  readonly content?: ContentPayload;
  readonly routeFamily?: string;
  readonly sourcePath?: string;
  readonly categoryLabel?: string;
  readonly departmentIds?: readonly string[];
  readonly campusIds?: readonly string[];
  readonly documentIds?: readonly string[];
}

export type PublicContentEntity =
  | CampusEntity
  | DepartmentEntity
  | ProgramEntity
  | PersonEntity
  | NoticeEntity
  | EventEntity
  | NewsEntity
  | AchievementEntity
  | PublicationEntity
  | DocumentEntity
  | GenericPageEntity;

export type SnapshotKind = "bit-mesra-public-content-snapshot";

export interface SnapshotGenerator {
  readonly id: string;
  readonly version: string;
}

export interface SnapshotSourceEvidence {
  readonly runId: string;
  readonly evidenceManifestSha256?: string;
  readonly evidenceLabel?: string;
}

export interface SnapshotCompatibility {
  readonly contractVersion: 1;
  readonly minimumReaderContractVersion: 1;
  readonly snapshotSchemaVersion: 2;
  readonly minimumReaderSnapshotSchemaVersion: 2;
}

export interface NormalizedEntityCollections {
  readonly campuses: readonly CampusEntity[];
  readonly departments: readonly DepartmentEntity[];
  readonly programs: readonly ProgramEntity[];
  readonly people: readonly PersonEntity[];
  readonly notices: readonly NoticeEntity[];
  readonly events: readonly EventEntity[];
  readonly news: readonly NewsEntity[];
  readonly achievements: readonly AchievementEntity[];
  readonly publications: readonly PublicationEntity[];
  readonly documents: readonly DocumentEntity[];
  readonly genericPages: readonly GenericPageEntity[];
}

export interface NormalizedSnapshotV2 {
  readonly snapshotKind: SnapshotKind;
  readonly snapshotVersion: number;
  readonly schemaVersion: 2;
  readonly generatedAt: string;
  readonly generator: SnapshotGenerator;
  readonly sourceEvidence: SnapshotSourceEvidence;
  readonly compatibility: SnapshotCompatibility;
  readonly entities: NormalizedEntityCollections;
}

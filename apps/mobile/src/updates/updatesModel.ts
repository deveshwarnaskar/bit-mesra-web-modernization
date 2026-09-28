import type {
  DocumentEntity,
  EventEntity,
  NewsEntity,
  NoticeEntity,
  SourceLink,
} from "../content/contracts";
import type { MobileContentRepository } from "../content/repository";
import { convertSourceHtmlToCopyText } from "../academics/sourceCopy";

export interface RelationshipReference {
  readonly id: string;
  readonly title?: string;
}

export interface DocumentRelationshipReference {
  readonly id: string;
  readonly title?: string;
  readonly originalUrl?: string;
  readonly filename?: string;
  readonly mimeType?: string;
}

export interface NoticePresentationModel {
  readonly id: string;
  readonly slug?: string;
  readonly title: string;
  readonly summary?: string;
  readonly noticeNumber?: string;
  readonly publishedAt?: string;
  readonly sourceDateLabel?: string;
  readonly documentIds: readonly string[];
  readonly departmentIds: readonly string[];
  readonly campusIds: readonly string[];
  readonly programIds: readonly string[];
  readonly tags: readonly string[];
  readonly audienceIds: readonly string[];
  readonly sourceCopyText: string;
  readonly provenanceCount: number;
  readonly sourceLinks: readonly SourceLink[];
  readonly relatedDepartments: readonly RelationshipReference[];
  readonly relatedCampuses: readonly RelationshipReference[];
  readonly relatedPrograms: readonly RelationshipReference[];
  readonly relatedDocuments: readonly DocumentRelationshipReference[];
}

export interface NewsPresentationModel {
  readonly id: string;
  readonly slug?: string;
  readonly title: string;
  readonly summary?: string;
  readonly publishedAt?: string;
  readonly sourceDateLabel?: string;
  readonly departmentIds: readonly string[];
  readonly campusIds: readonly string[];
  readonly programIds: readonly string[];
  readonly documentIds: readonly string[];
  readonly tags: readonly string[];
  readonly audienceIds: readonly string[];
  readonly sourceCopyText: string;
  readonly provenanceCount: number;
  readonly sourceLinks: readonly SourceLink[];
  readonly relatedDepartments: readonly RelationshipReference[];
  readonly relatedCampuses: readonly RelationshipReference[];
  readonly relatedPrograms: readonly RelationshipReference[];
  readonly relatedDocuments: readonly DocumentRelationshipReference[];
}

export interface EventPresentationModel {
  readonly id: string;
  readonly slug?: string;
  readonly title: string;
  readonly summary?: string;
  readonly startsAt?: string;
  readonly endsAt?: string;
  readonly locationLabel?: string;
  readonly location?: string;
  readonly departmentIds: readonly string[];
  readonly campusIds: readonly string[];
  readonly documentIds: readonly string[];
  readonly tags: readonly string[];
  readonly audienceIds: readonly string[];
  readonly sourceCopyText: string;
  readonly provenanceCount: number;
  readonly sourceLinks: readonly SourceLink[];
  readonly relatedDepartments: readonly RelationshipReference[];
  readonly relatedCampuses: readonly RelationshipReference[];
  readonly relatedDocuments: readonly DocumentRelationshipReference[];
}

export interface DocumentPresentationModel {
  readonly id: string;
  readonly slug?: string;
  readonly title: string;
  readonly summary?: string;
  readonly originalUrl: string;
  readonly filename?: string;
  readonly mimeType?: string;
  readonly byteSize?: number;
  readonly publishedDate?: string;
  readonly sha256?: string;
  readonly archiveStatus?: string;
  readonly relatedEntityIds: readonly string[];
  readonly sourcePageUrls: readonly string[];
  readonly tags: readonly string[];
  readonly audienceIds: readonly string[];
  readonly sourceCopyText: string;
  readonly provenanceCount: number;
  readonly sourceLinks: readonly SourceLink[];
}

export interface PublicUpdatesViewModel {
  readonly notices: readonly NoticePresentationModel[];
  readonly news: readonly NewsPresentationModel[];
  readonly events: readonly EventPresentationModel[];
  readonly documents: readonly DocumentPresentationModel[];
  readonly noticeCount: number;
  readonly newsCount: number;
  readonly eventCount: number;
  readonly documentCount: number;
}

export function resolveEntityRelationships<
  K extends "departments" | "campuses" | "programs"
>(
  repository: MobileContentRepository,
  collection: K,
  ids?: readonly string[]
): readonly RelationshipReference[] {
  if (!ids || !Array.isArray(ids)) {
    return [];
  }
  return ids.map((id) => {
    const resolved = repository.getById(collection, id);
    if (
      resolved &&
      typeof resolved === "object" &&
      "title" in resolved &&
      typeof resolved.title === "string"
    ) {
      return { id, title: resolved.title };
    }
    return { id };
  });
}

export function resolveDocumentRelationships(
  repository: MobileContentRepository,
  ids?: readonly string[]
): readonly DocumentRelationshipReference[] {
  if (!ids || !Array.isArray(ids)) {
    return [];
  }
  return ids.map((id) => {
    const resolved = repository.getById("documents", id);
    if (resolved) {
      return {
        id,
        title: resolved.title,
        originalUrl: resolved.originalUrl,
        filename: resolved.filename,
        mimeType: resolved.mimeType,
      };
    }
    return { id };
  });
}

export function mapNoticeEntity(
  entity: NoticeEntity,
  repository: MobileContentRepository
): NoticePresentationModel {
  return {
    id: entity.id,
    slug: entity.slug,
    title: entity.title,
    summary: entity.summary,
    noticeNumber: entity.noticeNumber,
    publishedAt: entity.publishedAt,
    sourceDateLabel: entity.sourceDateLabel,
    documentIds: entity.documentIds ? [...entity.documentIds] : [],
    departmentIds: entity.departmentIds ? [...entity.departmentIds] : [],
    campusIds: entity.campusIds ? [...entity.campusIds] : [],
    programIds: entity.programIds ? [...entity.programIds] : [],
    tags: entity.tags ? [...entity.tags] : [],
    audienceIds: entity.audienceIds ? [...entity.audienceIds] : [],
    sourceCopyText: convertSourceHtmlToCopyText(entity.bodyHtml),
    provenanceCount: entity.provenance ? entity.provenance.length : 0,
    sourceLinks: entity.sourceLinks ? entity.sourceLinks.map((link) => ({ ...link })) : [],
    relatedDepartments: resolveEntityRelationships(
      repository,
      "departments",
      entity.departmentIds
    ),
    relatedCampuses: resolveEntityRelationships(
      repository,
      "campuses",
      entity.campusIds
    ),
    relatedPrograms: resolveEntityRelationships(
      repository,
      "programs",
      entity.programIds
    ),
    relatedDocuments: resolveDocumentRelationships(
      repository,
      entity.documentIds
    ),
  };
}

export function mapNewsEntity(
  entity: NewsEntity,
  repository: MobileContentRepository
): NewsPresentationModel {
  return {
    id: entity.id,
    slug: entity.slug,
    title: entity.title,
    summary: entity.summary,
    publishedAt: entity.publishedAt,
    sourceDateLabel: entity.sourceDateLabel,
    departmentIds: entity.departmentIds ? [...entity.departmentIds] : [],
    campusIds: entity.campusIds ? [...entity.campusIds] : [],
    programIds: entity.programIds ? [...entity.programIds] : [],
    documentIds: entity.documentIds ? [...entity.documentIds] : [],
    tags: entity.tags ? [...entity.tags] : [],
    audienceIds: entity.audienceIds ? [...entity.audienceIds] : [],
    sourceCopyText: convertSourceHtmlToCopyText(entity.bodyHtml),
    provenanceCount: entity.provenance ? entity.provenance.length : 0,
    sourceLinks: entity.sourceLinks ? entity.sourceLinks.map((link) => ({ ...link })) : [],
    relatedDepartments: resolveEntityRelationships(
      repository,
      "departments",
      entity.departmentIds
    ),
    relatedCampuses: resolveEntityRelationships(
      repository,
      "campuses",
      entity.campusIds
    ),
    relatedPrograms: resolveEntityRelationships(
      repository,
      "programs",
      entity.programIds
    ),
    relatedDocuments: resolveDocumentRelationships(
      repository,
      entity.documentIds
    ),
  };
}

export function mapEventEntity(
  entity: EventEntity,
  repository: MobileContentRepository
): EventPresentationModel {
  return {
    id: entity.id,
    slug: entity.slug,
    title: entity.title,
    summary: entity.summary,
    startsAt: entity.startsAt,
    endsAt: entity.endsAt,
    locationLabel: entity.locationLabel,
    location: entity.location,
    departmentIds: entity.departmentIds ? [...entity.departmentIds] : [],
    campusIds: entity.campusIds ? [...entity.campusIds] : [],
    documentIds: entity.documentIds ? [...entity.documentIds] : [],
    tags: entity.tags ? [...entity.tags] : [],
    audienceIds: entity.audienceIds ? [...entity.audienceIds] : [],
    sourceCopyText: convertSourceHtmlToCopyText(entity.bodyHtml),
    provenanceCount: entity.provenance ? entity.provenance.length : 0,
    sourceLinks: entity.sourceLinks ? entity.sourceLinks.map((link) => ({ ...link })) : [],
    relatedDepartments: resolveEntityRelationships(
      repository,
      "departments",
      entity.departmentIds
    ),
    relatedCampuses: resolveEntityRelationships(
      repository,
      "campuses",
      entity.campusIds
    ),
    relatedDocuments: resolveDocumentRelationships(
      repository,
      entity.documentIds
    ),
  };
}

export function mapDocumentEntity(
  entity: DocumentEntity
): DocumentPresentationModel {
  return {
    id: entity.id,
    slug: entity.slug,
    title: entity.title,
    summary: entity.summary,
    originalUrl: entity.originalUrl,
    filename: entity.filename,
    mimeType: entity.mimeType,
    byteSize: entity.byteSize,
    publishedDate: entity.publishedDate,
    sha256: entity.sha256,
    archiveStatus: entity.archiveStatus,
    relatedEntityIds: entity.relatedEntityIds
      ? [...entity.relatedEntityIds]
      : [],
    sourcePageUrls: entity.sourcePageUrls ? [...entity.sourcePageUrls] : [],
    tags: entity.tags ? [...entity.tags] : [],
    audienceIds: entity.audienceIds ? [...entity.audienceIds] : [],
    sourceCopyText: entity.bodyHtml
      ? convertSourceHtmlToCopyText(entity.bodyHtml)
      : "",
    provenanceCount: entity.provenance ? entity.provenance.length : 0,
    sourceLinks: entity.sourceLinks ? entity.sourceLinks.map((link) => ({ ...link })) : [],
  };
}

export function createPublicUpdatesViewModel(
  repository: MobileContentRepository
): PublicUpdatesViewModel {
  const noticesList = repository.list("notices");
  const newsList = repository.list("news");
  const eventsList = repository.list("events");
  const documentsList = repository.list("documents");

  const notices = noticesList.map((n) => mapNoticeEntity(n, repository));
  const news = newsList.map((n) => mapNewsEntity(n, repository));
  const events = eventsList.map((e) => mapEventEntity(e, repository));
  const documents = documentsList.map((d) => mapDocumentEntity(d));

  return {
    notices,
    news,
    events,
    documents,
    noticeCount: notices.length,
    newsCount: news.length,
    eventCount: events.length,
    documentCount: documents.length,
  };
}

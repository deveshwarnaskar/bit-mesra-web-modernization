import type {
  AchievementEntity,
  BreadcrumbItem,
  CampusEntity,
  GenericPageEntity,
  PersonEntity,
  PublicationEntity,
  SourceLink,
} from "../content/contracts";
import type { MobileContentRepository } from "../content/repository";
import { convertSourceHtmlToCopyText } from "../academics/sourceCopy";

export interface GenericPublicPagePresentationModel {
  readonly id: string;
  readonly slug?: string;
  readonly title: string;
  readonly summary?: string;
  readonly bodyHtml: string;
  readonly plainText: string;
  readonly sourceCopyText: string;
  readonly tags: readonly string[];
  readonly audienceIds: readonly string[];
  readonly breadcrumbs: readonly BreadcrumbItem[];
  readonly sourceLinks: readonly SourceLink[];
  readonly documentIds: readonly string[];
  readonly provenanceCount: number;
  readonly routeFamily?: string;
  readonly sourcePath?: string;
  readonly categoryLabel?: string;
  readonly departmentIds: readonly string[];
  readonly campusIds: readonly string[];
}

export interface CampusPresentationModel {
  readonly id: string;
  readonly slug?: string;
  readonly title: string;
  readonly summary?: string;
  readonly bodyHtml?: string;
  readonly sourceCopyText: string;
  readonly locationLabel?: string;
  readonly address?: string;
  readonly city?: string;
  readonly state?: string;
  readonly pincode?: string;
  readonly contactEmail?: string;
  readonly contactPhone?: string;
  readonly websiteUrl?: string;
  readonly code?: string;
  readonly establishedYear?: number;
  readonly departmentIds: readonly string[];
  readonly programIds: readonly string[];
  readonly noticeIds: readonly string[];
  readonly sourceLinks: readonly SourceLink[];
  readonly provenanceCount: number;
}

export interface AchievementPresentationModel {
  readonly id: string;
  readonly slug?: string;
  readonly title: string;
  readonly summary?: string;
  readonly bodyHtml?: string;
  readonly sourceCopyText: string;
  readonly sourceDateLabel?: string;
  readonly departmentIds: readonly string[];
  readonly campusIds: readonly string[];
  readonly documentIds: readonly string[];
  readonly sourceLinks: readonly SourceLink[];
  readonly provenanceCount: number;
}

export interface PublicationPresentationModel {
  readonly id: string;
  readonly slug?: string;
  readonly title: string;
  readonly summary?: string;
  readonly bodyHtml?: string;
  readonly sourceCopyText: string;
  readonly citationText: string;
  readonly authorsText?: string;
  readonly yearLabel?: string;
  readonly categoryLabel?: string;
  readonly departmentIds: readonly string[];
  readonly campusIds: readonly string[];
  readonly documentIds: readonly string[];
  readonly sourceLinks: readonly SourceLink[];
  readonly provenanceCount: number;
}

export interface ResearcherPresentationModel {
  readonly id: string;
  readonly slug?: string;
  readonly title: string;
  readonly designation?: string;
  readonly researchAreas: readonly string[];
  readonly departmentIds: readonly string[];
  readonly campusIds: readonly string[];
}

export interface ResolvedDocumentReference {
  readonly id: string;
  readonly title?: string;
  readonly originalUrl?: string;
  readonly mimeType?: string;
  readonly filename?: string;
}

export interface PublicInformationViewModel {
  readonly researchPage?: GenericPublicPagePresentationModel;
  readonly admissionsPage?: GenericPublicPagePresentationModel;
  readonly placementsPage?: GenericPublicPagePresentationModel;
  readonly campusLifePage?: GenericPublicPagePresentationModel;
  readonly campuses: readonly CampusPresentationModel[];
  readonly achievements: readonly AchievementPresentationModel[];
  readonly publications: readonly PublicationPresentationModel[];
  readonly researchers: readonly ResearcherPresentationModel[];
  readonly campusCount: number;
  readonly achievementCount: number;
  readonly publicationCount: number;
  readonly researcherCount: number;
}

export function mapGenericPublicPage(
  entity: GenericPageEntity
): GenericPublicPagePresentationModel {
  return {
    id: entity.id,
    slug: entity.slug,
    title: entity.title,
    summary: entity.summary,
    bodyHtml: entity.bodyHtml,
    plainText: entity.plainText,
    sourceCopyText: convertSourceHtmlToCopyText(entity.bodyHtml),
    tags: entity.tags ? [...entity.tags] : [],
    audienceIds: entity.audienceIds ? [...entity.audienceIds] : [],
    breadcrumbs: entity.breadcrumbs ? entity.breadcrumbs.map((b) => ({ ...b })) : [],
    sourceLinks: entity.sourceLinks ? entity.sourceLinks.map((l) => ({ ...l })) : [],
    documentIds: entity.documentIds ? [...entity.documentIds] : [],
    provenanceCount: entity.provenance ? entity.provenance.length : 0,
    routeFamily: entity.routeFamily,
    sourcePath: entity.sourcePath,
    categoryLabel: entity.categoryLabel,
    departmentIds: entity.departmentIds ? [...entity.departmentIds] : [],
    campusIds: entity.campusIds ? [...entity.campusIds] : [],
  };
}

export function mapCampusEntity(
  entity: CampusEntity
): CampusPresentationModel {
  return {
    id: entity.id,
    slug: entity.slug,
    title: entity.title,
    summary: entity.summary,
    bodyHtml: entity.bodyHtml,
    sourceCopyText: convertSourceHtmlToCopyText(entity.bodyHtml),
    locationLabel: entity.locationLabel,
    address: entity.address,
    city: entity.city,
    state: entity.state,
    pincode: entity.pincode,
    contactEmail: entity.contactEmail,
    contactPhone: entity.contactPhone,
    websiteUrl: entity.websiteUrl,
    code: entity.code,
    establishedYear: entity.establishedYear,
    departmentIds: entity.departmentIds ? [...entity.departmentIds] : [],
    programIds: entity.programIds ? [...entity.programIds] : [],
    noticeIds: entity.noticeIds ? [...entity.noticeIds] : [],
    sourceLinks: entity.sourceLinks ? entity.sourceLinks.map((l) => ({ ...l })) : [],
    provenanceCount: entity.provenance ? entity.provenance.length : 0,
  };
}

export function mapAchievementEntity(
  entity: AchievementEntity
): AchievementPresentationModel {
  return {
    id: entity.id,
    slug: entity.slug,
    title: entity.title,
    summary: entity.summary,
    bodyHtml: entity.bodyHtml,
    sourceCopyText: convertSourceHtmlToCopyText(entity.bodyHtml),
    sourceDateLabel: entity.sourceDateLabel,
    departmentIds: entity.departmentIds ? [...entity.departmentIds] : [],
    campusIds: entity.campusIds ? [...entity.campusIds] : [],
    documentIds: entity.documentIds ? [...entity.documentIds] : [],
    sourceLinks: entity.sourceLinks ? entity.sourceLinks.map((l) => ({ ...l })) : [],
    provenanceCount: entity.provenance ? entity.provenance.length : 0,
  };
}

export function mapPublicationEntity(
  entity: PublicationEntity
): PublicationPresentationModel {
  return {
    id: entity.id,
    slug: entity.slug,
    title: entity.title,
    summary: entity.summary,
    bodyHtml: entity.bodyHtml,
    sourceCopyText: convertSourceHtmlToCopyText(entity.bodyHtml),
    citationText: entity.citationText,
    authorsText: entity.authorsText,
    yearLabel: entity.yearLabel,
    categoryLabel: entity.categoryLabel,
    departmentIds: entity.departmentIds ? [...entity.departmentIds] : [],
    campusIds: entity.campusIds ? [...entity.campusIds] : [],
    documentIds: entity.documentIds ? [...entity.documentIds] : [],
    sourceLinks: entity.sourceLinks ? entity.sourceLinks.map((l) => ({ ...l })) : [],
    provenanceCount: entity.provenance ? entity.provenance.length : 0,
  };
}

export function mapResearcherEntity(
  entity: PersonEntity
): ResearcherPresentationModel {
  return {
    id: entity.id,
    slug: entity.slug,
    title: entity.title,
    designation: entity.designation,
    researchAreas: entity.researchAreas ? [...entity.researchAreas] : [],
    departmentIds: entity.departmentIds ? [...entity.departmentIds] : [],
    campusIds: entity.campusIds ? [...entity.campusIds] : [],
  };
}

export function resolvePageDocuments(
  repository: MobileContentRepository,
  documentIds?: readonly string[]
): readonly ResolvedDocumentReference[] {
  if (!documentIds || !Array.isArray(documentIds)) {
    return [];
  }
  return documentIds.map((id) => {
    const doc = repository.getById("documents", id);
    if (!doc) {
      return { id };
    }
    return {
      id: doc.id,
      title: doc.title,
      originalUrl: doc.originalUrl,
      mimeType: doc.mimeType,
      filename: doc.filename,
    };
  });
}

export function createPublicInformationViewModel(
  repository: MobileContentRepository
): PublicInformationViewModel {
  const genericPages = repository.list("genericPages") || [];

  const researchPageEntity = genericPages.find((p) => p.sourcePath === "/research");
  const admissionsPageEntity = genericPages.find((p) => p.sourcePath === "/admissions");
  const placementsPageEntity = genericPages.find((p) => p.sourcePath === "/placements");
  const campusLifePageEntity = genericPages.find((p) => p.sourcePath === "/campus-life");

  const researchPage = researchPageEntity ? mapGenericPublicPage(researchPageEntity) : undefined;
  const admissionsPage = admissionsPageEntity ? mapGenericPublicPage(admissionsPageEntity) : undefined;
  const placementsPage = placementsPageEntity ? mapGenericPublicPage(placementsPageEntity) : undefined;
  const campusLifePage = campusLifePageEntity ? mapGenericPublicPage(campusLifePageEntity) : undefined;

  const rawCampuses = repository.list("campuses") || [];
  const campuses = rawCampuses.map(mapCampusEntity);

  const rawAchievements = repository.list("achievements") || [];
  const achievements = rawAchievements.map(mapAchievementEntity);

  const rawPublications = repository.list("publications") || [];
  const publications = rawPublications.map(mapPublicationEntity);

  const rawPeople = repository.list("people") || [];
  const researchers = rawPeople
    .filter((p) => Array.isArray(p.researchAreas) && p.researchAreas.length > 0)
    .map(mapResearcherEntity);

  return {
    researchPage,
    admissionsPage,
    placementsPage,
    campusLifePage,
    campuses,
    achievements,
    publications,
    researchers,
    campusCount: campuses.length,
    achievementCount: achievements.length,
    publicationCount: publications.length,
    researcherCount: researchers.length,
  };
}

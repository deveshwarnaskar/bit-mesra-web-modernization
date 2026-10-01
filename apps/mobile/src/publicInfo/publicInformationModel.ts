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
  readonly aboutPage?: GenericPublicPagePresentationModel;
  readonly researchPage?: GenericPublicPagePresentationModel;
  readonly admissionsPage?: GenericPublicPagePresentationModel;
  readonly placementsPage?: GenericPublicPagePresentationModel;
  readonly campusLifePage?: GenericPublicPagePresentationModel;
  readonly aboutPages: readonly GenericPublicPagePresentationModel[];
  readonly researchPages: readonly GenericPublicPagePresentationModel[];
  readonly admissionsPages: readonly GenericPublicPagePresentationModel[];
  readonly placementsPages: readonly GenericPublicPagePresentationModel[];
  readonly campusLifePages: readonly GenericPublicPagePresentationModel[];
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

export function mapGenericPageAsCampus(
  entity: GenericPageEntity
): CampusPresentationModel {
  return {
    id: entity.id,
    slug: entity.slug,
    title: entity.title,
    summary: entity.summary,
    bodyHtml: entity.bodyHtml,
    sourceCopyText: convertSourceHtmlToCopyText(entity.bodyHtml),
    websiteUrl: entity.provenance[0]?.sourceUrl,
    departmentIds: entity.departmentIds ? [...entity.departmentIds] : [],
    programIds: [],
    noticeIds: [],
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

const ABOUT_SOURCE_PATHS = [
  "/about",
  "/display/content/1/357",
  "/content/1/30",
  "/content/1/444",
] as const;

const RESEARCH_SOURCE_PATHS = [
  "/research",
  "/Other-Department-Pages/content/1/202/61",
  "/Other-Department-Pages/content/1/202/62",
  "/Other-Department-Pages/content/1/202/63",
] as const;

const PLACEMENT_SOURCE_PATHS = [
  "/placements",
  "/Visit-Other-Department/1/183",
  "/Other-Department-Pages/content/1/183/10",
  "/Other-Department-Pages/content/1/183/159",
  "/Other-Department-Pages/content/1/183/178",
  "/content/1/40",
  "/content/4/116",
  "/content/7/148",
  "/content/8/100",
  "/content/10/152",
] as const;

const CAMPUS_LIFE_SOURCE_PATHS = [
  "/campus-life",
  "/content/1/233",
] as const;

const CAMPUS_LANDING_SOURCE_PATHS = [
  "/1",
  "/4",
  "/5",
  "/7",
  "/8",
  "/10",
  "/12",
] as const;

function selectGenericPages(
  pages: readonly GenericPageEntity[],
  orderedSourcePaths: readonly string[]
): readonly GenericPageEntity[] {
  const byPath = new Map(
    pages
      .filter((page) => typeof page.sourcePath === "string")
      .map((page) => [page.sourcePath as string, page] as const)
  );
  return orderedSourcePaths
    .map((sourcePath) => byPath.get(sourcePath))
    .filter((page): page is GenericPageEntity => Boolean(page));
}

function sortGenericPagesBySourcePath(
  pages: readonly GenericPageEntity[]
): readonly GenericPageEntity[] {
  return [...pages].sort(
    (a, b) =>
      (a.sourcePath ?? "").localeCompare(b.sourcePath ?? "") ||
      a.title.localeCompare(b.title) ||
      a.id.localeCompare(b.id)
  );
}

export function createPublicInformationViewModel(
  repository: MobileContentRepository
): PublicInformationViewModel {
  const genericPages = repository.list("genericPages") || [];

  const aboutEntities = selectGenericPages(genericPages, ABOUT_SOURCE_PATHS);
  const researchEntities = selectGenericPages(
    genericPages,
    RESEARCH_SOURCE_PATHS
  );
  const placementEntities = selectGenericPages(
    genericPages,
    PLACEMENT_SOURCE_PATHS
  );
  const campusLifeEntities = selectGenericPages(
    genericPages,
    CAMPUS_LIFE_SOURCE_PATHS
  );

  const admissionEntities = sortGenericPagesBySourcePath(
    genericPages.filter(
      (page) =>
        page.sourcePath === "/admissions" ||
        page.routeFamily?.toLocaleLowerCase() === "admission"
    )
  );

  const aboutPages = aboutEntities.map(mapGenericPublicPage);
  const researchPages = researchEntities.map(mapGenericPublicPage);
  const admissionsPages = admissionEntities.map(mapGenericPublicPage);
  const placementsPages = placementEntities.map(mapGenericPublicPage);
  const campusLifePages = campusLifeEntities.map(mapGenericPublicPage);

  const aboutPage = aboutPages[0];
  const researchPage =
    researchPages.find(
      (page) => page.sourcePath === "/Other-Department-Pages/content/1/202/61"
    ) ?? researchPages[0];
  const admissionsPage =
    admissionsPages.find(
      (page) => page.sourcePath === "/admission/1/department/11"
    ) ?? admissionsPages[0];
  const placementsPage =
    placementsPages.find(
      (page) => page.sourcePath === "/Visit-Other-Department/1/183"
    ) ?? placementsPages[0];
  const campusLifePage =
    campusLifePages.find((page) => page.sourcePath === "/content/1/233") ??
    campusLifePages[0];

  const rawCampuses = repository.list("campuses") || [];
  const campuses =
    rawCampuses.length > 0
      ? rawCampuses.map(mapCampusEntity)
      : selectGenericPages(genericPages, CAMPUS_LANDING_SOURCE_PATHS).map(
          mapGenericPageAsCampus
        );

  const rawAchievements = repository.list("achievements") || [];
  const achievements = rawAchievements.map(mapAchievementEntity);

  const rawPublications = repository.list("publications") || [];
  const publications = rawPublications.map(mapPublicationEntity);

  const rawPeople = repository.list("people") || [];
  const researchers = rawPeople
    .filter((person) => person.researchAreas?.length)
    .map(mapResearcherEntity);

  return {
    aboutPage,
    researchPage,
    admissionsPage,
    placementsPage,
    campusLifePage,
    aboutPages,
    researchPages,
    admissionsPages,
    placementsPages,
    campusLifePages,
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

import type {
  DepartmentEntity,
  ProgramDegreeLevel,
  ProgramEntity,
} from "../content/contracts";
import type { MobileContentRepository } from "../content/repository";
import { convertSourceHtmlToCopyText } from "./sourceCopy";

export interface AcademicDepartmentCardModel {
  readonly id: string;
  readonly slug?: string;
  readonly title: string;
  readonly summary?: string;
  readonly code?: string;
  readonly contactEmail?: string;
  readonly contactPhone?: string;
  readonly location?: string;
  readonly campusIds: readonly string[];
  readonly programIds: readonly string[];
  readonly personIds: readonly string[];
  readonly noticeIds: readonly string[];
  readonly sourceCopyText: string;
  readonly provenanceCount: number;
  readonly sourceLinksCount: number;
}

export interface AcademicProgramCardModel {
  readonly id: string;
  readonly slug?: string;
  readonly title: string;
  readonly summary?: string;
  readonly degreeLevel?: ProgramDegreeLevel;
  readonly duration?: string;
  readonly programCode?: string;
  readonly intake?: number;
  readonly departmentIds: readonly string[];
  readonly campusIds: readonly string[];
  readonly sourceCopyText: string;
  readonly provenanceCount: number;
  readonly sourceLinksCount: number;
}

export interface AcademicCatalogViewModel {
  readonly departments: readonly AcademicDepartmentCardModel[];
  readonly programs: readonly AcademicProgramCardModel[];
  readonly departmentCount: number;
  readonly programCount: number;
  readonly campusCount: number;
}

export interface ResolvedRelation {
  readonly id: string;
  readonly title: string;
}

/** Mesra department pages use campus id 1 in the reviewed source URL. */
export function isMesraDepartmentRecord(dept: DepartmentEntity): boolean {
  return dept.provenance?.some((source) =>
    /^https?:\/\/[^/]*bitmesra\.ac\.in\/edudepartment\/1\/\d+(?:[/?#]|$)/i.test(source.sourceUrl)
    && !/\/edudepartment\/1\/500(?:[/?#]|$)/.test(source.sourceUrl)
  ) ?? false;
}

export function mapDepartmentToCardModel(
  dept: DepartmentEntity
): AcademicDepartmentCardModel {
  return {
    id: dept.id,
    slug: dept.slug,
    title: dept.title,
    summary: dept.summary,
    code: dept.code,
    contactEmail: dept.contactEmail,
    contactPhone: dept.contactPhone,
    location: dept.location,
    campusIds: dept.campusIds || [],
    programIds: dept.programIds || [],
    personIds: dept.personIds || [],
    noticeIds: dept.noticeIds || [],
    sourceCopyText: convertSourceHtmlToCopyText(dept.bodyHtml),
    provenanceCount: dept.provenance ? dept.provenance.length : 0,
    sourceLinksCount: dept.sourceLinks ? dept.sourceLinks.length : 0,
  };
}

export function mapProgramToCardModel(
  prog: ProgramEntity
): AcademicProgramCardModel {
  return {
    id: prog.id,
    slug: prog.slug,
    title: prog.title,
    summary: prog.summary,
    degreeLevel: prog.degreeLevel,
    duration: prog.duration,
    programCode: prog.programCode,
    intake: prog.intake,
    departmentIds: prog.departmentIds || [],
    campusIds: prog.campusIds || [],
    sourceCopyText: convertSourceHtmlToCopyText(prog.bodyHtml),
    provenanceCount: prog.provenance ? prog.provenance.length : 0,
    sourceLinksCount: prog.sourceLinks ? prog.sourceLinks.length : 0,
  };
}

export function createAcademicCatalogViewModel(
  repository: MobileContentRepository
): AcademicCatalogViewModel {
  const deptEntities = repository.list("departments") || [];
  const progEntities = repository.list("programs") || [];
  const campusEntities = repository.list("campuses") || [];

  const departments = deptEntities.map(mapDepartmentToCardModel);
  const programs = progEntities.map(mapProgramToCardModel);

  return {
    departments,
    programs,
    departmentCount: departments.length,
    programCount: programs.length,
    campusCount: campusEntities.length,
  };
}

export function resolveRelatedPrograms(
  repository: MobileContentRepository,
  programIds?: readonly string[]
): readonly ResolvedRelation[] {
  if (!programIds || programIds.length === 0) return [];
  const result: ResolvedRelation[] = [];
  for (const id of programIds) {
    const prog = repository.getById("programs", id);
    if (prog && prog.title) {
      result.push({ id: prog.id, title: prog.title });
    }
  }
  return result;
}

export function resolveRelatedDepartments(
  repository: MobileContentRepository,
  departmentIds?: readonly string[]
): readonly ResolvedRelation[] {
  if (!departmentIds || departmentIds.length === 0) return [];
  const result: ResolvedRelation[] = [];
  for (const id of departmentIds) {
    const dept = repository.getById("departments", id);
    if (dept && dept.title) {
      result.push({ id: dept.id, title: dept.title });
    }
  }
  return result;
}

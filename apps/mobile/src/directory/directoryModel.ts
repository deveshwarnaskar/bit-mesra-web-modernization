import type { PersonEntity } from "../content/contracts";
import type { MobileContentRepository } from "../content/repository";
import { convertSourceHtmlToCopyText } from "../academics/sourceCopy";

export interface DirectoryPersonCardModel {
  readonly id: string;
  readonly slug?: string;
  readonly title: string;
  readonly summary?: string;
  readonly designation?: string;
  readonly role?: string;
  readonly qualifications?: string;
  readonly joinedDate?: string;
  readonly workExperience?: string;
  readonly emailAddresses: readonly string[];
  readonly phoneNumbers: readonly string[];
  readonly researchAreas: readonly string[];
  readonly officeAddress?: string;
  readonly departmentIds: readonly string[];
  readonly campusIds: readonly string[];
  readonly sourceCopyText: string;
  readonly provenanceCount: number;
  readonly sourceLinksCount: number;
  readonly profileImageUrl?: string;
}

export interface DirectoryViewModel {
  readonly people: readonly DirectoryPersonCardModel[];
  readonly peopleCount: number;
  readonly departmentCount: number;
  readonly campusCount: number;
}

export interface ResolvedRelation {
  readonly id: string;
  readonly title: string;
}

export function mapPersonToDirectoryModel(
  person: PersonEntity
): DirectoryPersonCardModel {
  return {
    id: person.id,
    slug: person.slug,
    title: person.title,
    summary: person.summary,
    designation: person.designation,
    role: person.role,
    qualifications: person.qualifications,
    joinedDate: person.joinedDate,
    workExperience: person.workExperience,
    emailAddresses: person.emailAddresses || [],
    phoneNumbers: person.phoneNumbers || [],
    researchAreas: person.researchAreas || [],
    officeAddress: person.officeAddress,
    departmentIds: person.departmentIds || [],
    campusIds: person.campusIds || [],
    sourceCopyText: convertSourceHtmlToCopyText(person.bodyHtml),
    provenanceCount: person.provenance ? person.provenance.length : 0,
    sourceLinksCount: person.sourceLinks ? person.sourceLinks.length : 0,
    profileImageUrl: person.profileImageUrl,
  };
}

export function createDirectoryViewModel(
  repository: MobileContentRepository
): DirectoryViewModel {
  const peopleEntities = repository.list("people") || [];
  const deptEntities = repository.list("departments") || [];
  const campusEntities = repository.list("campuses") || [];

  const people = peopleEntities.map(mapPersonToDirectoryModel);

  return {
    people,
    peopleCount: people.length,
    departmentCount: deptEntities.length,
    campusCount: campusEntities.length,
  };
}

export function resolvePersonDepartments(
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

export function resolvePersonCampuses(
  repository: MobileContentRepository,
  campusIds?: readonly string[]
): readonly ResolvedRelation[] {
  if (!campusIds || campusIds.length === 0) return [];
  const result: ResolvedRelation[] = [];
  for (const id of campusIds) {
    const campus = repository.getById("campuses", id);
    if (campus && campus.title) {
      result.push({ id: campus.id, title: campus.title });
    }
  }
  return result;
}

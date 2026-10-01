import type { ContentRepository } from "./repository";
import type {
  Campus,
  Department,
  Document,
  Notice,
  Person,
  Program,
} from "./types";

export interface DepartmentPageContent {
  readonly department: Department;
  readonly campuses: readonly Campus[];
  readonly programs: readonly Program[];
  readonly people: readonly Person[];
  readonly notices: readonly Notice[];
  readonly documents: readonly Document[];
}

function sortByTitleThenId<T extends { readonly title: string; readonly id: string }>(
  items: readonly T[]
): T[] {
  return [...items].sort((a, b) => {
    const titleComparison = a.title.localeCompare(b.title);
    return titleComparison !== 0
      ? titleComparison
      : a.id.localeCompare(b.id);
  });
}

function sortNotices(items: readonly Notice[]): Notice[] {
  return [...items].sort((a, b) => {
    const timeA = a.publishedAt ? Date.parse(a.publishedAt) : 0;
    const timeB = b.publishedAt ? Date.parse(b.publishedAt) : 0;
    if (timeA !== timeB) {
      return timeB - timeA;
    }
    const titleComparison = a.title.localeCompare(b.title);
    return titleComparison !== 0
      ? titleComparison
      : a.id.localeCompare(b.id);
  });
}

function sortDocuments(items: readonly Document[]): Document[] {
  return [...items].sort((a, b) => {
    const timeA = a.publishedDate ? Date.parse(a.publishedDate) : 0;
    const timeB = b.publishedDate ? Date.parse(b.publishedDate) : 0;
    if (timeA !== timeB) {
      return timeB - timeA;
    }
    const titleComparison = a.title.localeCompare(b.title);
    return titleComparison !== 0
      ? titleComparison
      : a.id.localeCompare(b.id);
  });
}

/**
 * Compose every public relation needed by the WEB-012 department template.
 *
 * The function deliberately depends only on ContentRepository. It neither
 * imports fixtures nor assumes crawler storage details, so WEB-020 can replace
 * the backing repository without changing the template.
 */
export async function getDepartmentPageContent(
  repository: ContentRepository,
  slug: string
): Promise<DepartmentPageContent | null> {
  const department = await repository.getDepartment(slug);
  if (!department) {
    return null;
  }

  const [
    allCampuses,
    allPrograms,
    people,
    notices,
    documents,
  ] = await Promise.all([
    repository.getCampuses(),
    repository.getPrograms(),
    repository.getPeople({ departmentId: department.id }),
    repository.getNotices({ departmentId: department.id }),
    repository.getDocuments({ relatedEntityId: department.id }),
  ]);

  const campusIds = new Set(department.campusIds);
  const campuses = allCampuses.filter((campus) => campusIds.has(campus.id));
  const programs = allPrograms.filter((program) =>
    program.departmentIds.includes(department.id)
  );

  return Object.freeze({
    department,
    campuses: Object.freeze(sortByTitleThenId(campuses)),
    programs: Object.freeze(sortByTitleThenId(programs)),
    people: Object.freeze(sortByTitleThenId(people)),
    notices: Object.freeze(sortNotices(notices)),
    documents: Object.freeze(sortDocuments(documents)),
  });
}

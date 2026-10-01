import type { ContentRepository } from "./repository";
import type {
  Campus,
  Department,
  Document,
  Program,
} from "./types";

export interface ProgramPageContent {
  readonly program: Program;
  readonly departments: readonly Department[];
  readonly campuses: readonly Campus[];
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
 * Compose WEB-013 programme content entirely through ContentRepository.
 */
export async function getProgramPageContent(
  repository: ContentRepository,
  slug: string
): Promise<ProgramPageContent | null> {
  const program = await repository.getProgram(slug);
  if (!program) {
    return null;
  }

  const [allDepartments, allCampuses, documents] = await Promise.all([
    repository.getDepartments(),
    repository.getCampuses(),
    repository.getDocuments({ relatedEntityId: program.id }),
  ]);

  const departmentIds = new Set(program.departmentIds);
  const campusIds = new Set(program.campusIds ?? []);

  return Object.freeze({
    program,
    departments: Object.freeze(
      sortByTitleThenId(
        allDepartments.filter((department) =>
          departmentIds.has(department.id)
        )
      )
    ),
    campuses: Object.freeze(
      sortByTitleThenId(
        allCampuses.filter((campus) => campusIds.has(campus.id))
      )
    ),
    documents: Object.freeze(sortDocuments(documents)),
  });
}

import type {
  Campus,
  ContentRepository,
  Department,
  Document,
  Event,
  Notice,
  Person,
  Program,
  SearchResult,
  SiteSettings,
} from "@/lib/content";

/**
 * Compile-only test fixture verifying that a hypothetical consumer or mock
 * repository typechecks against the canonical ContentRepository contract signature.
 *
 * This file contains no runtime logic and no fake institutional data.
 */
declare const repository: ContentRepository;

async function _verifyTypeSignatures(): Promise<void> {
  const settings: SiteSettings = await repository.getSiteSettings();
  void settings;

  const campuses: Campus[] = await repository.getCampuses();
  void campuses;

  const departments: Department[] = await repository.getDepartments();
  void departments;

  const departmentOrNull: Department | null = await repository.getDepartment("dept-slug");
  void departmentOrNull;

  const programs: Program[] = await repository.getPrograms();
  void programs;

  const programOrNull: Program | null = await repository.getProgram("prog-slug");
  void programOrNull;

  const people: Person[] = await repository.getPeople({ departmentId: "dept-1" });
  void people;

  const personOrNull: Person | null = await repository.getPerson("person-slug");
  void personOrNull;

  const notices: Notice[] = await repository.getNotices({ status: "current" });
  void notices;

  if (notices[0]) {
    const noticeDepartmentIds: readonly string[] = notices[0].departmentIds;
    const noticeCampusIds: readonly string[] = notices[0].campusIds;
    const noticeProgramIds: readonly string[] = notices[0].programIds;
    void noticeDepartmentIds;
    void noticeCampusIds;
    void noticeProgramIds;
  }

  const noticeOrNull: Notice | null = await repository.getNotice("notice-slug");
  void noticeOrNull;

  const events: Event[] = await repository.getEvents({ status: "current" });
  void events;

  const eventOrNull: Event | null = await repository.getEvent("event-slug");
  void eventOrNull;

  const documents: Document[] = await repository.getDocuments({ mimeType: "application/pdf" });
  void documents;

  const searchResults: SearchResult[] = await repository.search("query");
  void searchResults;
}

void _verifyTypeSignatures;

import type { ContentRepository } from "./repository";
import type {
  Campus,
  Department,
  Event,
  Notice,
  Program,
  SiteSettings,
} from "./types";

/**
 * Structured content contract for the public homepage.
 *
 * All data is sourced via ContentRepository, deterministically sorted,
 * filtered to current status, and returned as immutable data structures.
 */
export interface HomePageContent {
  readonly siteSettings: SiteSettings;
  readonly departments: readonly Department[];
  readonly programs: readonly Program[];
  readonly notices: readonly Notice[];
  readonly events: readonly Event[];
  readonly campuses: readonly Campus[];
}

/**
 * Server-side composition helper for the homepage.
 *
 * Retrieves public information from the given ContentRepository,
 * enforces deterministic sorting and filtering (e.g. current notices and events),
 * and returns an immutable structure for rendering.
 */
export async function getHomepageContent(
  repository: ContentRepository
): Promise<HomePageContent> {
  const [
    siteSettings,
    allDepartments,
    allPrograms,
    rawNotices,
    rawEvents,
    allCampuses,
  ] = await Promise.all([
    repository.getSiteSettings(),
    repository.getDepartments(),
    repository.getPrograms(),
    repository.getNotices({ status: "current" }),
    repository.getEvents({ status: "current" }),
    repository.getCampuses(),
  ]);

  // Deterministic sorting for departments: title asc, then id asc
  const sortedDepartments = [...allDepartments].sort((a, b) => {
    const titleCmp = a.title.localeCompare(b.title);
    if (titleCmp !== 0) return titleCmp;
    return a.id.localeCompare(b.id);
  });

  // Deterministic sorting for programs: title asc, then id asc
  const sortedPrograms = [...allPrograms].sort((a, b) => {
    const titleCmp = a.title.localeCompare(b.title);
    if (titleCmp !== 0) return titleCmp;
    return a.id.localeCompare(b.id);
  });

  // Defensively ensure only current notices are included
  const currentNotices = rawNotices.filter(
    (n) => !n.status || n.status === "current"
  );

  // Deterministic sorting for notices: newest publishedAt first (descending),
  // then title asc, then id asc
  const sortedNotices = [...currentNotices].sort((a, b) => {
    const timeA = a.publishedAt ? new Date(a.publishedAt).getTime() : 0;
    const timeB = b.publishedAt ? new Date(b.publishedAt).getTime() : 0;
    if (timeB !== timeA) return timeB - timeA;
    const titleCmp = a.title.localeCompare(b.title);
    if (titleCmp !== 0) return titleCmp;
    return a.id.localeCompare(b.id);
  });

  // Defensively ensure only current events are included
  const currentEvents = rawEvents.filter(
    (e) => !e.status || e.status === "current"
  );

  // Deterministic sorting for events: earliest startsAt first (ascending),
  // then title asc, then id asc
  const sortedEvents = [...currentEvents].sort((a, b) => {
    const timeA = a.startsAt
      ? new Date(a.startsAt).getTime()
      : Number.MAX_SAFE_INTEGER;
    const timeB = b.startsAt
      ? new Date(b.startsAt).getTime()
      : Number.MAX_SAFE_INTEGER;
    if (timeA !== timeB) return timeA - timeB;
    const titleCmp = a.title.localeCompare(b.title);
    if (titleCmp !== 0) return titleCmp;
    return a.id.localeCompare(b.id);
  });

  // Deterministic sorting for campuses: title asc, then id asc
  const sortedCampuses = [...allCampuses].sort((a, b) => {
    const titleCmp = a.title.localeCompare(b.title);
    if (titleCmp !== 0) return titleCmp;
    return a.id.localeCompare(b.id);
  });

  return Object.freeze({
    siteSettings,
    departments: Object.freeze(sortedDepartments),
    programs: Object.freeze(sortedPrograms),
    notices: Object.freeze(sortedNotices),
    events: Object.freeze(sortedEvents),
    campuses: Object.freeze(sortedCampuses),
  });
}

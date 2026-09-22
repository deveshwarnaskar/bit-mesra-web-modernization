import type { ContentRepository } from "../repository";
import type {
  Campus,
  Department,
  Document,
  DocumentFilters,
  Event,
  EventFilters,
  Notice,
  NoticeFilters,
  PeopleFilters,
  Person,
  Program,
  SearchResult,
  SiteSettings,
} from "../types";
import {
  FIXTURE_CAMPUSES,
  FIXTURE_DEPARTMENTS,
  FIXTURE_DOCUMENTS,
  FIXTURE_EVENTS,
  FIXTURE_NOTICES,
  FIXTURE_PEOPLE,
  FIXTURE_PROGRAMS,
  FIXTURE_SITE_SETTINGS,
} from "./fixture-data";

/**
 * Map entity types to temporary section destinations on existing architectural route shells.
 */
function getSearchSectionHref(entityType: string): string {
  switch (entityType) {
    case "campus":
      return "/campuses";
    case "department":
      return "/academics";
    case "program":
      return "/academics";
    case "person":
      return "/faculty";
    case "notice":
      return "/notices";
    case "event":
      return "/events";
    default:
      return "/";
  }
}

/**
 * In-memory deterministic ContentRepository fixture implementation.
 *
 * Exists purely for frontend UI development and testing ahead of crawler-derived
 * normalized snapshots. All backing data is synthetic and uncoupled from real BIT facts.
 */
export class FixtureContentRepository implements ContentRepository {
  async getSiteSettings(): Promise<SiteSettings> {
    return { ...FIXTURE_SITE_SETTINGS };
  }

  async getCampuses(): Promise<Campus[]> {
    return [...FIXTURE_CAMPUSES];
  }

  async getDepartments(): Promise<Department[]> {
    return [...FIXTURE_DEPARTMENTS];
  }

  async getDepartment(slug: string): Promise<Department | null> {
    const found = FIXTURE_DEPARTMENTS.find((item) => item.slug === slug);
    return found ? { ...found } : null;
  }

  async getPrograms(): Promise<Program[]> {
    return [...FIXTURE_PROGRAMS];
  }

  async getProgram(slug: string): Promise<Program | null> {
    const found = FIXTURE_PROGRAMS.find((item) => item.slug === slug);
    return found ? { ...found } : null;
  }

  async getPeople(filters?: PeopleFilters): Promise<Person[]> {
    let result = FIXTURE_PEOPLE;
    if (filters?.departmentId) {
      result = result.filter((p) => p.departmentIds.includes(filters.departmentId!));
    }
    if (filters?.campusId) {
      result = result.filter((p) => p.campusIds.includes(filters.campusId!));
    }
    return result.map((p) => ({ ...p }));
  }

  async getPerson(slug: string): Promise<Person | null> {
    const found = FIXTURE_PEOPLE.find((item) => item.slug === slug);
    return found ? { ...found } : null;
  }

  async getNotices(filters?: NoticeFilters): Promise<Notice[]> {
    let result = FIXTURE_NOTICES;
    if (filters?.departmentId) {
      result = result.filter((n) => n.departmentIds.includes(filters.departmentId!));
    }
    if (filters?.campusId) {
      result = result.filter((n) => n.campusIds.includes(filters.campusId!));
    }
    if (filters?.status) {
      result = result.filter((n) => n.status === filters.status);
    }
    return result.map((n) => ({ ...n }));
  }

  async getNotice(slug: string): Promise<Notice | null> {
    const found = FIXTURE_NOTICES.find((item) => item.slug === slug);
    return found ? { ...found } : null;
  }

  async getEvents(filters?: EventFilters): Promise<Event[]> {
    let result = FIXTURE_EVENTS;
    if (filters?.status) {
      result = result.filter((e) => e.status === filters.status);
    }
    return result.map((e) => ({ ...e }));
  }

  async getEvent(slug: string): Promise<Event | null> {
    const found = FIXTURE_EVENTS.find((item) => item.slug === slug);
    return found ? { ...found } : null;
  }

  async getDocuments(filters?: DocumentFilters): Promise<Document[]> {
    let result = FIXTURE_DOCUMENTS;
    if (filters?.relatedEntityId) {
      result = result.filter((d) => d.relatedEntityIds.includes(filters.relatedEntityId!));
    }
    if (filters?.mimeType) {
      result = result.filter((d) => d.mimeType === filters.mimeType);
    }
    if (filters?.status) {
      result = result.filter((d) => d.status === filters.status);
    }
    return result.map((d) => ({ ...d }));
  }

  async search(query: string): Promise<SearchResult[]> {
    const trimmed = query.trim();
    if (!trimmed) {
      return [];
    }

    const lowerQuery = trimmed.toLowerCase();

    type Searchable = Campus | Department | Program | Person | Notice | Event;
    const allSearchable: readonly Searchable[] = [
      ...FIXTURE_CAMPUSES,
      ...FIXTURE_DEPARTMENTS,
      ...FIXTURE_PROGRAMS,
      ...FIXTURE_PEOPLE,
      ...FIXTURE_NOTICES,
      ...FIXTURE_EVENTS,
    ];

    const matched = allSearchable.filter((item) => {
      const matchTitle = item.title.toLowerCase().includes(lowerQuery);
      const matchSummary = item.summary ? item.summary.toLowerCase().includes(lowerQuery) : false;
      return matchTitle || matchSummary;
    });

    const sorted = [...matched].sort((a, b) => {
      const typeCmp = a.entityType.localeCompare(b.entityType);
      if (typeCmp !== 0) return typeCmp;
      const titleCmp = a.title.localeCompare(b.title);
      if (titleCmp !== 0) return titleCmp;
      return a.id.localeCompare(b.id);
    });

    return sorted.map((item) => ({
      id: item.id,
      entityType: item.entityType,
      title: item.title,
      href: getSearchSectionHref(item.entityType),
      summary: item.summary,
    }));
  }
}

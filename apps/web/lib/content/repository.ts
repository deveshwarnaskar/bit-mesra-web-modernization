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
} from "./types";

/**
 * Canonical frontend content repository abstraction.
 *
 * All public website components and pages must obtain institutional
 * content through this interface rather than importing data directly.
 *
 * Semantic expectations for implementations:
 * - Slug parameters are normalized application slugs, not arbitrary URLs.
 * - Single-entity lookup methods return the entity or null if not found.
 * - Collection query methods return an array (empty when no matches exist), never null.
 * - The search method returns an array (empty when no matches exist), never null.
 * - Implementations must not silently invent unverified factual content.
 */
export interface ContentRepository {
  getSiteSettings(): Promise<SiteSettings>;
  getCampuses(): Promise<Campus[]>;
  getDepartments(): Promise<Department[]>;
  getDepartment(slug: string): Promise<Department | null>;
  getPrograms(): Promise<Program[]>;
  getProgram(slug: string): Promise<Program | null>;
  getPeople(filters?: PeopleFilters): Promise<Person[]>;
  getPerson(slug: string): Promise<Person | null>;
  getNotices(filters?: NoticeFilters): Promise<Notice[]>;
  getNotice(slug: string): Promise<Notice | null>;
  getEvents(filters?: EventFilters): Promise<Event[]>;
  getEvent(slug: string): Promise<Event | null>;
  getDocuments(filters?: DocumentFilters): Promise<Document[]>;
  search(query: string): Promise<SearchResult[]>;
}

import type {
  AchievementEntity,
  CampusEntity,
  DepartmentEntity,
  DocumentEntity,
  EventEntity,
  NewsEntity,
  NoticeEntity,
  PersonEntity,
  ProgramEntity,
  PublicationEntity,
} from "../content/contracts";
import type { MobileContentRepository } from "../content/repository";

export interface HomeViewModel {
  readonly snapshotGeneratedAt: string;
  readonly snapshotVersion: number;
  readonly schemaVersion: number;
  readonly featuredCampus?: CampusEntity;
  readonly featuredDepartment?: DepartmentEntity;
  readonly featuredProgram?: ProgramEntity;
  readonly latestNotice?: NoticeEntity;
  readonly featuredEvent?: EventEntity;
  readonly featuredNews?: NewsEntity;
  readonly featuredAchievement?: AchievementEntity;
  readonly featuredPublication?: PublicationEntity;
  readonly featuredPerson?: PersonEntity;
  readonly featuredDocument?: DocumentEntity;
  readonly collectionCounts: {
    readonly campuses: number;
    readonly departments: number;
    readonly programs: number;
    readonly notices: number;
    readonly news: number;
    readonly events: number;
    readonly people: number;
    readonly achievements: number;
    readonly publications: number;
    readonly documents: number;
  };
}

export function createHomeViewModel(
  repository: MobileContentRepository,
): HomeViewModel {
  const metadata = repository.getSnapshotMetadata();

  const campuses = repository.list("campuses");
  const departments = repository.list("departments");
  const programs = repository.list("programs");
  const notices = repository.list("notices");
  const news = repository.list("news");
  const events = repository.list("events");
  const achievements = repository.list("achievements");
  const publications = repository.list("publications");
  const people = repository.list("people");
  const documents = repository.list("documents");

  return {
    snapshotGeneratedAt: metadata.generatedAt,
    snapshotVersion: metadata.snapshotVersion,
    schemaVersion: metadata.schemaVersion,
    featuredCampus: campuses[0],
    featuredDepartment: departments[0],
    featuredProgram: programs[0],
    latestNotice: notices[0],
    featuredNews: news[0],
    featuredEvent: events[0],
    featuredAchievement: achievements[0],
    featuredPublication: publications[0],
    featuredPerson: people[0],
    featuredDocument: documents[0],
    collectionCounts: {
      campuses: campuses.length,
      departments: departments.length,
      programs: programs.length,
      notices: notices.length,
      news: news.length,
      events: events.length,
      people: people.length,
      achievements: achievements.length,
      publications: publications.length,
      documents: documents.length,
    },
  };
}

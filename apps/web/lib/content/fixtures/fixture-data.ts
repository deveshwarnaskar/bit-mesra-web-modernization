import type {
  Campus,
  Department,
  Document,
  Event,
  Notice,
  Person,
  Program,
  SiteSettings,
  SourceProvenance,
} from "../types";

/**
 * Deterministic helper to construct synthetic provenance for fixture entities.
 * Reserved fixture domain: https://fixture.invalid
 * SHA-256: deterministic 64-character hexadecimal string
 * Verification: strictly "automatic" (never "bit-verified")
 */
function createFixtureProvenance(entityId: string, hexSuffix: string): readonly SourceProvenance[] {
  const baseHex = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
  const sha256 = baseHex.slice(0, 64 - hexSuffix.length) + hexSuffix;
  return [
    {
      sourceUrl: `https://fixture.invalid/source/${entityId}`,
      sourceSnapshotId: "fixture-snapshot-001",
      sourceSha256: sha256,
      extractedAt: "2026-09-22T00:00:00.000Z",
      extractorId: "fixture-generator",
      extractorVersion: "1",
      verification: "automatic",
    },
  ];
}

/**
 * Synthetic presentation settings for prototype development.
 */
export const FIXTURE_SITE_SETTINGS: SiteSettings = {
  siteName: "Synthetic Institutional Fixture",
  prototypeLabel: "SYNTHETIC FIXTURE DATA — NOT INSTITUTIONAL CONTENT",
};

/**
 * Synthetic campus fixtures.
 */
export const FIXTURE_CAMPUSES: readonly Campus[] = [
  {
    id: "campus-alpha",
    slug: "campus-alpha",
    entityType: "campus",
    title: "Fixture Campus Alpha",
    summary: "Synthetic fixture campus alpha for frontend testing",
    bodyHtml: "<p>Synthetic fixture campus alpha description.</p>",
    provenance: createFixtureProvenance("campus-alpha", "01"),
    status: "current",
    tags: ["fixture", "campus"],
    audienceIds: ["students", "faculty"],
  },
  {
    id: "campus-beta",
    slug: "campus-beta",
    entityType: "campus",
    title: "Fixture Campus Beta",
    summary: "Synthetic fixture campus beta for frontend testing",
    bodyHtml: "<p>Synthetic fixture campus beta description.</p>",
    provenance: createFixtureProvenance("campus-beta", "02"),
    status: "current",
    tags: ["fixture", "campus"],
    audienceIds: ["students", "faculty"],
  },
];

/**
 * Synthetic academic department fixtures.
 */
export const FIXTURE_DEPARTMENTS: readonly Department[] = [
  {
    id: "dept-alpha",
    slug: "dept-alpha",
    entityType: "department",
    title: "Fixture Department Alpha",
    summary: "Synthetic fixture department alpha summary",
    bodyHtml: "<p>Synthetic fixture department alpha description.</p>",
    provenance: createFixtureProvenance("dept-alpha", "11"),
    status: "current",
    tags: ["fixture", "department"],
    audienceIds: ["students", "researchers"],
    campusIds: ["campus-alpha"],
  },
  {
    id: "dept-beta",
    slug: "dept-beta",
    entityType: "department",
    title: "Fixture Department Beta",
    summary: "Synthetic fixture department beta summary",
    bodyHtml: "<p>Synthetic fixture department beta description.</p>",
    provenance: createFixtureProvenance("dept-beta", "12"),
    status: "current",
    tags: ["fixture", "department"],
    audienceIds: ["students", "researchers"],
    campusIds: ["campus-beta"],
  },
];

/**
 * Synthetic degree or academic programme fixtures.
 */
export const FIXTURE_PROGRAMS: readonly Program[] = [
  {
    id: "prog-alpha",
    slug: "prog-alpha",
    entityType: "program",
    title: "Fixture Program Alpha",
    summary: "Synthetic fixture program alpha summary",
    bodyHtml:
      "<section><h2>Programme overview</h2><p>Synthetic fixture program alpha curriculum overview.</p><h2>Eligibility</h2><p>Synthetic eligibility requirements for programme alpha.</p></section>",
    contentSections: [
      {
        heading: "Programme overview",
        anchor: "programme-overview",
        bodyHtml:
          "<p>Synthetic fixture program alpha curriculum overview.</p>",
        order: 0,
      },
      {
        heading: "Eligibility",
        anchor: "eligibility",
        bodyHtml:
          "<p>Synthetic eligibility requirements for programme alpha.</p>",
        order: 1,
      },
    ],
    sourceLinks: [
      {
        url: "https://fixture.invalid/programs/alpha/handbook",
        kind: "document",
        label: "Synthetic programme alpha handbook",
        relatedEntityId: "prog-alpha",
      },
    ],
    provenance: createFixtureProvenance("prog-alpha", "21"),
    status: "current",
    tags: ["fixture", "program"],
    audienceIds: ["prospective-students", "students"],
    departmentIds: ["dept-alpha"],
    campusIds: ["campus-alpha"],
    degreeLevel: "ug",
    duration: "4 synthetic years",
    programCode: "FIX-UG-A",
    intake: 60,
    objectivesHtml:
      "<p>Synthetic objectives for programme alpha.</p>",
    outcomesHtml:
      "<p>Synthetic outcomes for programme alpha.</p>",
  },
  {
    id: "prog-beta",
    slug: "prog-beta",
    entityType: "program",
    title: "Fixture Program Beta",
    summary: "Synthetic fixture program beta summary",
    bodyHtml:
      "<section><h2>Programme overview</h2><p>Synthetic fixture program beta curriculum overview.</p><h2>Eligibility</h2><p>Synthetic eligibility requirements for programme beta.</p></section>",
    contentSections: [
      {
        heading: "Programme overview",
        anchor: "programme-overview",
        bodyHtml:
          "<p>Synthetic fixture program beta curriculum overview.</p>",
        order: 0,
      },
      {
        heading: "Eligibility",
        anchor: "eligibility",
        bodyHtml:
          "<p>Synthetic eligibility requirements for programme beta.</p>",
        order: 1,
      },
    ],
    sourceLinks: [],
    provenance: createFixtureProvenance("prog-beta", "22"),
    status: "current",
    tags: ["fixture", "program"],
    audienceIds: ["prospective-students", "students"],
    departmentIds: ["dept-beta"],
    campusIds: ["campus-beta"],
    degreeLevel: "pg",
    duration: "2 synthetic years",
    programCode: "FIX-PG-B",
    intake: 30,
  },
];

/**
 * Synthetic faculty and staff fixtures.
 * Distinct membership distribution:
 * - person-alpha: belongs to dept-alpha and campus-alpha
 * - person-beta: belongs to dept-beta and campus-beta
 * - person-gamma: belongs to dept-alpha and campus-beta (demonstrating cross-combination AND filter)
 */
export const FIXTURE_PEOPLE: readonly Person[] = [
  {
    id: "person-alpha",
    slug: "person-alpha",
    entityType: "person",
    title: "Fixture Person Alpha",
    summary: "Synthetic fixture faculty member alpha",
    bodyHtml: "<p>Synthetic biography for fixture person alpha.</p>",
    provenance: createFixtureProvenance("person-alpha", "31"),
    status: "current",
    tags: ["fixture", "faculty"],
    audienceIds: ["faculty", "students"],
    departmentIds: ["dept-alpha"],
    campusIds: ["campus-alpha"],
  },
  {
    id: "person-beta",
    slug: "person-beta",
    entityType: "person",
    title: "Fixture Person Beta",
    summary: "Synthetic fixture faculty member beta",
    bodyHtml: "<p>Synthetic biography for fixture person beta.</p>",
    provenance: createFixtureProvenance("person-beta", "32"),
    status: "current",
    tags: ["fixture", "faculty"],
    audienceIds: ["faculty", "students"],
    departmentIds: ["dept-beta"],
    campusIds: ["campus-beta"],
  },
  {
    id: "person-gamma",
    slug: "person-gamma",
    entityType: "person",
    title: "Fixture Person Gamma",
    summary: "Synthetic fixture researcher gamma",
    bodyHtml: "<p>Synthetic biography for fixture person gamma.</p>",
    provenance: createFixtureProvenance("person-gamma", "33"),
    status: "current",
    tags: ["fixture", "researcher"],
    audienceIds: ["researchers", "faculty"],
    departmentIds: ["dept-alpha"],
    campusIds: ["campus-beta"],
  },
];

/**
 * Synthetic official notice fixtures.
 */
export const FIXTURE_NOTICES: readonly Notice[] = [
  {
    id: "notice-alpha",
    slug: "notice-alpha",
    entityType: "notice",
    title: "Fixture Notice Alpha",
    summary: "Synthetic fixture notice alpha announcement",
    bodyHtml: "<p>Synthetic content for fixture notice alpha.</p>",
    provenance: createFixtureProvenance("notice-alpha", "41"),
    status: "current",
    tags: ["fixture", "notice"],
    audienceIds: ["students"],
    publishedAt: "2026-09-15T09:00:00.000Z",
    documentIds: ["doc-alpha"],
    departmentIds: ["dept-alpha"],
    campusIds: ["campus-alpha"],
    programIds: ["prog-alpha"],
  },
  {
    id: "notice-beta",
    slug: "notice-beta",
    entityType: "notice",
    title: "Fixture Notice Beta",
    summary: "Synthetic fixture notice beta announcement",
    bodyHtml: "<p>Synthetic content for fixture notice beta.</p>",
    provenance: createFixtureProvenance("notice-beta", "42"),
    status: "archive",
    tags: ["fixture", "notice"],
    audienceIds: ["faculty"],
    publishedAt: "2026-08-10T09:00:00.000Z",
    documentIds: ["doc-beta"],
    departmentIds: ["dept-beta"],
    campusIds: ["campus-beta"],
    programIds: ["prog-beta"],
  },
  {
    id: "notice-gamma",
    slug: "notice-gamma",
    entityType: "notice",
    title: "Fixture Notice Gamma",
    summary: "Synthetic fixture notice gamma announcement",
    bodyHtml: "<p>Synthetic content for fixture notice gamma.</p>",
    provenance: createFixtureProvenance("notice-gamma", "43"),
    status: "review",
    tags: ["fixture", "notice"],
    audienceIds: ["students", "faculty"],
    publishedAt: "2026-09-20T09:00:00.000Z",
    documentIds: ["doc-alpha", "doc-beta"],
    departmentIds: ["dept-alpha"],
    campusIds: ["campus-beta"],
    programIds: ["prog-alpha"],
  },
];

/**
 * Synthetic event fixtures.
 */
export const FIXTURE_EVENTS: readonly Event[] = [
  {
    id: "event-alpha",
    slug: "event-alpha",
    entityType: "event",
    title: "Fixture Event Alpha",
    summary: "Synthetic fixture academic symposium alpha",
    bodyHtml: "<p>Synthetic schedule for fixture event alpha.</p>",
    provenance: createFixtureProvenance("event-alpha", "51"),
    status: "current",
    tags: ["fixture", "event"],
    audienceIds: ["students", "faculty"],
    startsAt: "2026-10-01T10:00:00.000Z",
    endsAt: "2026-10-01T12:00:00.000Z",
  },
  {
    id: "event-beta",
    slug: "event-beta",
    entityType: "event",
    title: "Fixture Event Beta",
    summary: "Synthetic fixture research workshop beta",
    bodyHtml: "<p>Synthetic schedule for fixture event beta.</p>",
    provenance: createFixtureProvenance("event-beta", "52"),
    status: "archive",
    tags: ["fixture", "event"],
    audienceIds: ["researchers"],
    startsAt: "2026-08-01T14:00:00.000Z",
    endsAt: "2026-08-01T16:00:00.000Z",
  },
];

/**
 * Synthetic document fixtures.
 */
export const FIXTURE_DOCUMENTS: readonly Document[] = [
  {
    id: "doc-alpha",
    slug: "doc-alpha",
    entityType: "document",
    title: "Fixture Document Alpha",
    summary: "Synthetic fixture PDF document alpha",
    bodyHtml: "<p>Synthetic attachment document alpha.</p>",
    provenance: createFixtureProvenance("doc-alpha", "61"),
    status: "current",
    tags: ["fixture", "document"],
    audienceIds: ["students"],
    originalUrl: "https://fixture.invalid/docs/alpha.pdf",
    mimeType: "application/pdf",
    byteSize: 102400,
    publishedDate: "2026-09-01",
    relatedEntityIds: ["dept-alpha", "notice-alpha", "prog-alpha"],
    sourcePageUrls: ["https://fixture.invalid/source/dept-alpha"],
    archiveStatus: "current",
  },
  {
    id: "doc-beta",
    slug: "doc-beta",
    entityType: "document",
    title: "Fixture Document Beta",
    summary: "Synthetic fixture plain text document beta",
    bodyHtml: "<p>Synthetic attachment document beta.</p>",
    provenance: createFixtureProvenance("doc-beta", "62"),
    status: "archive",
    tags: ["fixture", "document"],
    audienceIds: ["faculty"],
    originalUrl: "https://fixture.invalid/docs/beta.txt",
    mimeType: "text/plain",
    byteSize: 2048,
    publishedDate: "2026-08-01",
    relatedEntityIds: ["dept-beta", "notice-beta", "prog-beta"],
    sourcePageUrls: ["https://fixture.invalid/source/dept-beta"],
    archiveStatus: "archive",
  },
];

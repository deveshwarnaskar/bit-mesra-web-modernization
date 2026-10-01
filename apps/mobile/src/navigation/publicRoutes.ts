export interface PublicRoute {
  readonly path: string;
  readonly label: string;
  readonly description: string;
  readonly eyebrow?: string;
}

/**
 * Canonical list of all approved public information route paths in the mobile prototype.
 * Strictly public-information route shells only; no private or protected systems.
 */
export const APPROVED_PUBLIC_ROUTE_PATHS = [
  "/",
  "/about",
  "/admissions",
  "/academics",
  "/research",
  "/campus-life",
  "/placements",
  "/news-events",
  "/campuses",
  "/notices",
  "/search",
  "/directory",
] as const;

export type ApprovedPublicRoutePath = (typeof APPROVED_PUBLIC_ROUTE_PATHS)[number];

/**
 * Public navigation route shells rendered on the home screen.
 * Descriptions are navigation copy only; institutional facts come from the normalized public snapshot.
 */
export const PUBLIC_ROUTES: readonly PublicRoute[] = [
  {
    path: "/about",
    label: "About",
    description: "Governance, leadership, institutional history, and heritage.",
    eyebrow: "Institution",
  },
  {
    path: "/admissions",
    label: "Admissions",
    description: "Degree programs, eligibility criteria, and enrollment procedures.",
    eyebrow: "Enrollment",
  },
  {
    path: "/academics",
    label: "Academics",
    description: "Academic departments, faculties, and curricula outlines.",
    eyebrow: "Education",
  },
  {
    path: "/research",
    label: "Research",
    description: "Scholarly publications, research initiatives, and laboratory facilities.",
    eyebrow: "Discovery",
  },
  {
    path: "/campus-life",
    label: "Campus Life",
    description: "Student amenities, housing, recreational facilities, and campus culture.",
    eyebrow: "Community",
  },
  {
    path: "/placements",
    label: "Placements",
    description: "Corporate recruitment records, industry partnerships, and career support.",
    eyebrow: "Careers",
  },
  {
    path: "/news-events",
    label: "News & Events",
    description: "Academic calendars, seminars, symposiums, and public notices.",
    eyebrow: "Happenings",
  },
  {
    path: "/campuses",
    label: "Campuses",
    description: "Main campus and extension center locations and facilities.",
    eyebrow: "Locations",
  },
  {
    path: "/notices",
    label: "Notices",
    description: "Official administrative announcements and public circulars.",
    eyebrow: "Disclosures",
  },
  {
    path: "/search",
    label: "Search",
    description: "Institutional directory, faculty, and academic program lookup.",
    eyebrow: "Discovery",
  },
  {
    path: "/directory",
    label: "Directory",
    description: "Departmental office contacts and faculty communication registry.",
    eyebrow: "Contacts",
  },
] as const;

export const PUBLIC_NAV_ROUTES = PUBLIC_ROUTES;

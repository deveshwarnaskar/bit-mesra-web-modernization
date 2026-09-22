export interface NavItem {
  readonly label: string;
  readonly href: string;
}

export const PRIMARY_NAV_ITEMS: readonly NavItem[] = [
  { label: "About", href: "/about" },
  { label: "Admissions", href: "/admissions" },
  { label: "Academics", href: "/academics" },
  { label: "Research", href: "/research" },
  { label: "Campus Life", href: "/campus-life" },
  { label: "Placements", href: "/placements" },
  { label: "Campuses", href: "/campuses" },
] as const;

export const UTILITY_NAV_ITEMS: readonly NavItem[] = [
  { label: "Faculty", href: "/faculty" },
  { label: "Notices", href: "/notices" },
  { label: "Events", href: "/events" },
  { label: "Search", href: "/search" },
] as const;

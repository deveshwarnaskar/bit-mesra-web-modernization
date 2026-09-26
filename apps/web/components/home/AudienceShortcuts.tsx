import Link from "next/link";

interface AudienceShortcut {
  readonly label: string;
  readonly href: string;
  readonly description: string;
}

const AUDIENCE_SHORTCUTS: readonly AudienceShortcut[] = [
  {
    label: "Prospective Students",
    href: "/admissions",
    description: "Admissions criteria, degree programs, and application timelines.",
  },
  {
    label: "Current Students",
    href: "/campus-life",
    description: "Campus facilities, student housing, amenities, and community activities.",
  },
  {
    label: "Faculty & Staff",
    href: "/faculty",
    description: "Academic directory, faculty profiles, and departmental appointments.",
  },
  {
    label: "Researchers",
    href: "/research",
    description: "Research domains, laboratory centers, and scholarly publications.",
  },
  {
    label: "Recruiters",
    href: "/placements",
    description: "Corporate recruitment records, industry partnerships, and career services.",
  },
  {
    label: "Alumni",
    href: "/about",
    description: "Institutional governance, heritage, history, and leadership.",
  },
];

export function AudienceShortcuts() {
  return (
    <section aria-labelledby="audience-shortcuts-heading" className="space-y-4">
      <div>
        <h2
          id="audience-shortcuts-heading"
          className="text-xl font-bold tracking-tight text-[var(--color-heading)] sm:text-2xl"
        >
          Explore by Audience
        </h2>
        <p className="mt-1 text-sm text-[var(--color-text-muted)]">
          Direct navigation pathways organized by community role.
        </p>
      </div>

      <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3" role="list">
        {AUDIENCE_SHORTCUTS.map((item) => (
          <li key={item.href}>
            <Link
              href={item.href}
              className="group block h-full rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-5 shadow-subtle transition-colors hover:border-[var(--color-border-strong)] hover:bg-[var(--color-surface-muted)] focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-sm text-[var(--color-heading)] transition-colors group-hover:text-[var(--color-accent)]">
                  {item.label}
                </span>
                <span
                  aria-hidden="true"
                  className="text-sm text-[var(--color-text-muted)] transition-transform group-hover:translate-x-0.5"
                >
                  &rarr;
                </span>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-[var(--color-text-muted)]">
                {item.description}
              </p>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

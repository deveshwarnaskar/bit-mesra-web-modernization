import Link from "next/link";

interface QuickLink {
  readonly label: string;
  readonly href: string;
}

const QUICK_LINKS: readonly QuickLink[] = [
  { label: "Search", href: "/search" },
  { label: "Directory", href: "/faculty" },
  { label: "All Notices", href: "/notices" },
  { label: "All Events", href: "/events" },
  { label: "Campuses", href: "/campuses" },
];

export function QuickDiscoveryStrip() {
  return (
    <section
      aria-labelledby="quick-discovery-heading"
      className="rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-5 shadow-subtle space-y-3"
    >
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2
            id="quick-discovery-heading"
            className="text-base font-bold text-[var(--color-heading)]"
          >
            Quick Discovery
          </h2>
          <p className="text-xs text-[var(--color-text-muted)] mt-0.5">
            Direct access to institutional search, directory, and core resources.
          </p>
        </div>

        <ul className="flex flex-wrap items-center gap-2" role="list">
          {QUICK_LINKS.map((item) => (
            <li key={item.label}>
              <Link
                href={item.href}
                className="inline-flex items-center rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface-muted)] px-3.5 py-1.5 text-xs font-semibold text-[var(--color-heading)] transition-colors hover:border-[var(--color-border-strong)] hover:bg-[var(--color-surface)] hover:text-[var(--color-accent)] focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
              >
                {item.label}
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

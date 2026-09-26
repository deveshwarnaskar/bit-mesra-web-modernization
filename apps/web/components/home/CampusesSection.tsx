import Link from "next/link";
import type { Campus } from "@/lib/content/types";

export interface CampusesSectionProps {
  readonly campuses: readonly Campus[];
}

export function CampusesSection({ campuses }: CampusesSectionProps) {
  return (
    <section aria-labelledby="campuses-heading" className="space-y-4">
      <div className="flex items-baseline justify-between gap-2 border-b border-[var(--color-border)] pb-3">
        <div>
          <h2
            id="campuses-heading"
            className="text-xl font-bold tracking-tight text-[var(--color-heading)] sm:text-2xl"
          >
            Campuses &amp; Locations
          </h2>
          <p className="mt-1 text-sm text-[var(--color-text-muted)]">
            Explore institutional centers across multiple regions.
          </p>
        </div>
        <Link
          href="/campuses"
          className="text-sm font-semibold text-[var(--color-accent)] hover:underline inline-flex items-center gap-1 focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
        >
          View all campuses &rarr;
        </Link>
      </div>

      <ul className="grid grid-cols-1 sm:grid-cols-2 gap-4" role="list">
        {campuses.map((campus) => (
          <li key={campus.id}>
            <Link
              href="/campuses"
              className="group block h-full rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-5 shadow-subtle transition-colors hover:border-[var(--color-border-strong)] hover:bg-[var(--color-surface-muted)] focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
            >
              <div className="flex items-center justify-between">
                <h3 className="text-base font-semibold text-[var(--color-heading)] group-hover:text-[var(--color-accent)] transition-colors">
                  {campus.title}
                </h3>
                <span
                  aria-hidden="true"
                  className="text-sm text-[var(--color-text-muted)] group-hover:translate-x-0.5 transition-transform"
                >
                  &rarr;
                </span>
              </div>
              {campus.summary && (
                <p className="mt-2 text-xs leading-relaxed text-[var(--color-text-muted)]">
                  {campus.summary}
                </p>
              )}
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

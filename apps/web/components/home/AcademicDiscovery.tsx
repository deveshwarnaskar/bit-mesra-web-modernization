import Link from "next/link";
import type { Department, Program } from "@/lib/content/types";

export interface AcademicDiscoveryProps {
  readonly departments: readonly Department[];
  readonly programs: readonly Program[];
}

export function AcademicDiscovery({
  departments,
  programs,
}: AcademicDiscoveryProps) {
  return (
    <section aria-labelledby="academic-discovery-heading" className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-baseline sm:justify-between gap-2 border-b border-[var(--color-border)] pb-3">
        <div>
          <h2
            id="academic-discovery-heading"
            className="text-xl font-bold tracking-tight text-[var(--color-heading)] sm:text-2xl"
          >
            Academic Discovery
          </h2>
          <p className="mt-1 text-sm text-[var(--color-text-muted)]">
            Explore academic departments and degree programs.
          </p>
        </div>
        <Link
          href="/academics"
          className="text-sm font-semibold text-[var(--color-accent)] hover:underline inline-flex items-center gap-1 focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
        >
          View all academics &rarr;
        </Link>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Departments Sub-section */}
        <div className="space-y-3">
          <h3 className="text-base font-semibold text-[var(--color-heading)]">
            Departments
          </h3>
          <ul className="space-y-3" role="list">
            {departments.map((dept) => (
              <li key={dept.id}>
                <Link
                  href={`/academics/departments/${dept.slug}`}
                  className="group block rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4 shadow-subtle transition-colors hover:border-[var(--color-border-strong)] hover:bg-[var(--color-surface-muted)] focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
                >
                  <div className="flex items-center justify-between">
                    <h4 className="text-sm font-semibold text-[var(--color-heading)] group-hover:text-[var(--color-accent)] transition-colors">
                      {dept.title}
                    </h4>
                    <span
                      aria-hidden="true"
                      className="text-xs text-[var(--color-text-muted)] group-hover:translate-x-0.5 transition-transform"
                    >
                      &rarr;
                    </span>
                  </div>
                  {dept.summary && (
                    <p className="mt-1.5 text-xs leading-relaxed text-[var(--color-text-muted)]">
                      {dept.summary}
                    </p>
                  )}
                </Link>
              </li>
            ))}
          </ul>
        </div>

        {/* Programs Sub-section */}
        <div className="space-y-3">
          <h3 className="text-base font-semibold text-[var(--color-heading)]">
            Academic Programs
          </h3>
          <ul className="space-y-3" role="list">
            {programs.map((prog) => (
              <li key={prog.id}>
                <Link
                  href={`/academics/programs/${prog.slug}`}
                  className="group block rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4 shadow-subtle transition-colors hover:border-[var(--color-border-strong)] hover:bg-[var(--color-surface-muted)] focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
                >
                  <div className="flex items-center justify-between">
                    <h4 className="text-sm font-semibold text-[var(--color-heading)] group-hover:text-[var(--color-accent)] transition-colors">
                      {prog.title}
                    </h4>
                    <span
                      aria-hidden="true"
                      className="text-xs text-[var(--color-text-muted)] group-hover:translate-x-0.5 transition-transform"
                    >
                      &rarr;
                    </span>
                  </div>
                  {prog.summary && (
                    <p className="mt-1.5 text-xs leading-relaxed text-[var(--color-text-muted)]">
                      {prog.summary}
                    </p>
                  )}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

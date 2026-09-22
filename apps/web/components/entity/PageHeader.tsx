import type { ReactNode } from "react";

export interface PageHeaderProps {
  readonly title: string;
  readonly eyebrow?: string;
  readonly summary?: string;
  readonly status?: string;
  readonly children?: ReactNode;
  readonly className?: string;
}

/**
 * Reusable entity and page header presentation primitive (WEB-009).
 *
 * Provides a semantic, accessible header container with:
 * - A primary h1 heading for the page/entity title
 * - Optional eyebrow label for entity category or context
 * - Optional descriptive summary paragraph
 * - Optional status badge with explicit non-color-only text label
 * - Optional children slot for metadata or related actions
 *
 * This is a pure Server Component without client-side state.
 */
export function PageHeader({
  title,
  eyebrow,
  summary,
  status,
  children,
  className = "",
}: PageHeaderProps) {
  return (
    <header className={`border-b border-[var(--color-border)] pb-6 pt-4 ${className}`.trim()}>
      <div className="space-y-3">
        {eyebrow && (
          <p className="text-body-xs font-semibold uppercase tracking-wider text-[var(--color-text-muted)]">
            {eyebrow}
          </p>
        )}
        <div className="flex flex-wrap items-baseline gap-3">
          <h1 className="text-heading-xl font-bold tracking-tight text-[var(--color-heading)]">
            {title}
          </h1>
          {status && (
            <span className="inline-flex items-center rounded-[var(--radius-pill)] border border-[var(--color-border)] bg-[var(--color-surface-muted)] px-2.5 py-0.5 text-body-xs font-medium text-[var(--color-text)]">
              <span className="sr-only">Status: </span>
              {status}
            </span>
          )}
        </div>
        {summary && (
          <p className="max-w-prose text-body-lg leading-relaxed text-[var(--color-text-muted)]">
            {summary}
          </p>
        )}
        {children && <div className="pt-2">{children}</div>}
      </div>
    </header>
  );
}

export default PageHeader;

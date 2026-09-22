import type { ReactNode } from "react";

export interface ContentSectionProps {
  readonly heading: string;
  readonly headingLevel?: "h2" | "h3" | "h4";
  readonly description?: string;
  readonly id?: string;
  readonly children?: ReactNode;
  readonly className?: string;
}

/**
 * Reusable content section presentation primitive (WEB-009).
 *
 * Wraps detail section content inside a semantic <section> element
 * with configurable heading level hierarchy and optional section id for
 * fragment deep-linking.
 *
 * This is a pure Server Component without client-side state.
 */
export function ContentSection({
  heading,
  headingLevel = "h2",
  description,
  id,
  children,
  className = "",
}: ContentSectionProps) {
  const HeadingTag = headingLevel;
  const headingId = id ? `${id}-heading` : undefined;

  return (
    <section
      id={id}
      aria-labelledby={headingId}
      className={`space-y-4 py-4 ${className}`.trim()}
    >
      <div className="space-y-1">
        <HeadingTag
          id={headingId}
          className="text-heading-lg font-bold tracking-tight text-[var(--color-heading)]"
        >
          {heading}
        </HeadingTag>
        {description && (
          <p className="text-body-md text-[var(--color-text-muted)]">
            {description}
          </p>
        )}
      </div>
      {children && <div className="space-y-3">{children}</div>}
    </section>
  );
}

export default ContentSection;

import Link from "next/link";

export interface RelatedLinkItem {
  readonly label: string;
  readonly href: string;
  readonly external?: boolean;
  readonly description?: string;
}

export interface RelatedLinksProps {
  readonly links: readonly RelatedLinkItem[];
  readonly title?: string;
  readonly headingLevel?: "h2" | "h3" | "h4";
  readonly className?: string;
}

/**
 * Reusable related links presentation primitive (WEB-009).
 *
 * Renders an accessible list of internal or external related links using
 * semantic <ul> and <li> elements:
 * - Internal links use Next.js <Link>
 * - External links use standard <a> with safe rel="noopener noreferrer"
 * - External status is communicated textually and accessibly, not by color alone
 * - Handles empty link arrays gracefully by returning null
 *
 * This is a pure Server Component without client-side state.
 */
export function RelatedLinks({
  links,
  title,
  headingLevel = "h2",
  className = "",
}: RelatedLinksProps) {
  if (!links || links.length === 0) {
    return null;
  }

  const HeadingTag = headingLevel;

  return (
    <div className={`space-y-3 ${className}`.trim()}>
      {title && (
        <HeadingTag className="text-heading-md font-semibold text-[var(--color-heading)]">
          {title}
        </HeadingTag>
      )}
      <ul className="divide-y divide-[var(--color-border)] rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)]">
        {links.map((item, index) => {
          const isExternal =
            item.external ?? (item.href.startsWith("http://") || item.href.startsWith("https://"));

          return (
            <li key={`${item.href}-${index}`} className="p-4">
              <div className="flex flex-col gap-1">
                {isExternal ? (
                  <a
                    href={item.href}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 font-medium text-[var(--color-accent)] hover:text-[var(--color-accent-hover)] hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-focus)]"
                  >
                    <span>{item.label}</span>
                    <span aria-hidden="true" className="text-body-xs font-normal">
                      ↗
                    </span>
                    <span className="sr-only"> (opens in new tab)</span>
                  </a>
                ) : (
                  <Link
                    href={item.href}
                    className="inline-flex font-medium text-[var(--color-accent)] hover:text-[var(--color-accent-hover)] hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-focus)]"
                  >
                    {item.label}
                  </Link>
                )}
                {item.description && (
                  <p className="text-body-sm text-[var(--color-text-muted)]">
                    {item.description}
                  </p>
                )}
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

export default RelatedLinks;

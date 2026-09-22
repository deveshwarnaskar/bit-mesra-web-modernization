import type { ReactNode } from "react";

export interface MetadataItem {
  readonly label: string;
  readonly value: ReactNode;
}

export interface MetadataRowProps {
  readonly items: readonly MetadataItem[];
  readonly className?: string;
}

/**
 * Reusable compact metadata/fact renderer presentation primitive (WEB-009).
 *
 * Renders key-value entity attributes using semantic <dl>, <dt>, and <dd>
 * markup. Does not know entity-specific schemas or institutional facts.
 *
 * Handles empty arrays or empty items gracefully by rendering nothing (null).
 *
 * This is a pure Server Component without client-side state.
 */
export function MetadataRow({ items, className = "" }: MetadataRowProps) {
  if (!items || items.length === 0) {
    return null;
  }

  const validItems = items.filter(
    (item) => item && item.label != null && item.label !== "" && item.value != null && item.value !== ""
  );

  if (validItems.length === 0) {
    return null;
  }

  return (
    <dl
      className={`flex flex-wrap items-center gap-x-6 gap-y-2 border-y border-[var(--color-border)] py-3 text-body-sm ${className}`.trim()}
    >
      {validItems.map((item, index) => (
        <div key={`${item.label}-${index}`} className="flex items-baseline gap-1.5">
          <dt className="font-medium text-[var(--color-text-muted)]">{item.label}:</dt>
          <dd className="font-semibold text-[var(--color-heading)]">{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}

export default MetadataRow;

import type { ReactNode } from "react";

export type CalloutVariant = "info" | "warning" | "success" | "neutral";

export interface CalloutProps {
  readonly variant?: CalloutVariant;
  readonly title?: string;
  readonly children: ReactNode;
  readonly className?: string;
}

interface VariantStyle {
  readonly label: string;
  readonly borderClass: string;
  readonly bgClass: string;
  readonly textClass: string;
  readonly badgeClass: string;
}

const VARIANT_CONFIG: Record<CalloutVariant, VariantStyle> = {
  info: {
    label: "Notice",
    borderClass: "border-l-[var(--color-accent)]",
    bgClass: "bg-[var(--color-surface)]",
    textClass: "text-[var(--color-accent)]",
    badgeClass: "border-[var(--color-border)] bg-[var(--color-surface-muted)] text-[var(--color-accent)]",
  },
  warning: {
    label: "Warning",
    borderClass: "border-l-[var(--color-warning)]",
    bgClass: "bg-[var(--color-surface)]",
    textClass: "text-[var(--color-warning)]",
    badgeClass: "border-[var(--color-warning)] bg-[var(--color-surface-muted)] text-[var(--color-warning)]",
  },
  success: {
    label: "Success",
    borderClass: "border-l-[var(--color-success)]",
    bgClass: "bg-[var(--color-surface)]",
    textClass: "text-[var(--color-success)]",
    badgeClass: "border-[var(--color-success)] bg-[var(--color-surface-muted)] text-[var(--color-success)]",
  },
  neutral: {
    label: "Note",
    borderClass: "border-l-[var(--color-border-strong)]",
    bgClass: "bg-[var(--color-surface-muted)]",
    textClass: "text-[var(--color-text-muted)]",
    badgeClass: "border-[var(--color-border)] bg-[var(--color-surface)] text-[var(--color-text)]",
  },
};

/**
 * Reusable informational callout presentation primitive (WEB-009).
 *
 * Renders an informational, warning, success, or neutral callout banner.
 * Communicates variant meaning textually and structurally, never by color alone.
 *
 * Uses semantic <aside> element without role="alert", ensuring static
 * informational content does not trigger disruptive accessibility announcements.
 *
 * This is a pure Server Component without client-side state.
 */
export function Callout({
  variant = "info",
  title,
  children,
  className = "",
}: CalloutProps) {
  const config = VARIANT_CONFIG[variant] ?? VARIANT_CONFIG.info;

  return (
    <aside
      className={`rounded-[var(--radius-md)] border border-[var(--color-border)] border-l-4 p-4 shadow-subtle ${config.borderClass} ${config.bgClass} ${className}`.trim()}
    >
      <div className="space-y-1.5">
        <div className="flex flex-wrap items-baseline gap-2">
          <span
            className={`inline-flex items-center rounded-[var(--radius-sm)] border px-1.5 py-0.5 text-body-xs font-bold uppercase tracking-wider ${config.badgeClass}`}
          >
            {config.label}
          </span>
          {title && (
            <h3 className="text-body-md font-semibold text-[var(--color-heading)]">
              {title}
            </h3>
          )}
        </div>
        <div className="text-body-sm leading-relaxed text-[var(--color-text)]">
          {children}
        </div>
      </div>
    </aside>
  );
}

export default Callout;

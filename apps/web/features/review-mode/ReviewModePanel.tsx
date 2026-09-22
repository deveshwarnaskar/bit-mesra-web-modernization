import type { ContentStatus, SourceProvenance } from "@/lib/content/types";

export interface ReviewModePanelProps {
  readonly entityId: string;
  readonly entityType: string;
  readonly contentStatus?: ContentStatus;
  readonly provenance: readonly SourceProvenance[];
  readonly warnings?: readonly string[];
  readonly className?: string;
}

/**
 * Development-Only Review Mode Provenance Shell (WEB-010).
 *
 * Provides a collapsible, accessible inspector panel that allows reviewers
 * and template developers to inspect where rendered institutional content
 * came from (source URL, snapshot ID, SHA-256 hash, extraction timestamp,
 * extractor metadata, verification state, and review warnings).
 *
 * Strict Architectural Guarantees:
 * - Production Guard: Returns null when process.env.NODE_ENV === "production"
 * - Server Component: Pure server-rendered markup; uses native <details>/<summary>
 *   for interaction without any client JavaScript or hydration cost.
 * - No Crawler or Network Coupling: Renders only caller-supplied props.
 * - Non-color-only communication for statuses, verification states, and warnings.
 */
export function ReviewModePanel({
  entityId,
  entityType,
  contentStatus,
  provenance,
  warnings,
  className = "",
}: ReviewModePanelProps) {
  // Production guard: review-mode metadata must never render in production
  if (process.env.NODE_ENV === "production") {
    return null;
  }

  const hasProvenance = provenance && provenance.length > 0;
  const hasWarnings = warnings && warnings.length > 0;

  return (
    <details
      className={`rounded-[var(--radius-md)] border-2 border-dashed border-[var(--color-border-strong)] bg-[var(--color-surface-muted)] p-4 text-[var(--color-text)] ${className}`.trim()}
    >
      <summary className="cursor-pointer select-none font-semibold text-body-sm text-[var(--color-heading)] focus-visible:outline-2 focus-visible:outline-[var(--color-focus)] focus-visible:outline-offset-2">
        <span className="inline-flex flex-wrap items-center gap-2">
          <span className="rounded-[var(--radius-sm)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-1.5 py-0.5 text-body-xs font-bold uppercase tracking-wider text-[var(--color-text-muted)]">
            DEV REVIEW MODE
          </span>
          <span>
            Provenance Inspector:{" "}
            <code className="font-mono text-body-xs">
              {entityType}#{entityId}
            </code>
          </span>
        </span>
      </summary>

      <div className="mt-4 space-y-4 pt-2">
        {/* Entity Summary */}
        <dl className="grid grid-cols-1 gap-x-4 gap-y-2 border-y border-[var(--color-border)] py-3 text-body-xs sm:grid-cols-3">
          <div>
            <dt className="font-medium text-[var(--color-text-muted)]">Entity ID:</dt>
            <dd className="break-all font-mono font-semibold text-[var(--color-heading)]">
              {entityId}
            </dd>
          </div>
          <div>
            <dt className="font-medium text-[var(--color-text-muted)]">Entity Type:</dt>
            <dd className="font-mono font-semibold text-[var(--color-heading)]">
              {entityType}
            </dd>
          </div>
          {contentStatus && (
            <div>
              <dt className="font-medium text-[var(--color-text-muted)]">Content Status:</dt>
              <dd className="font-semibold capitalize text-[var(--color-heading)]">
                {contentStatus}
              </dd>
            </div>
          )}
        </dl>

        {/* Optional Review Warnings */}
        {hasWarnings && (
          <div className="space-y-1.5 rounded-[var(--radius-sm)] border border-[var(--color-warning)] bg-[var(--color-surface)] p-3">
            <p className="text-body-xs font-bold uppercase tracking-wider text-[var(--color-warning)]">
              Review Warnings ({warnings.length}):
            </p>
            <ul className="list-inside list-disc space-y-1 text-body-xs text-[var(--color-text)]">
              {warnings.map((warning, index) => (
                <li key={index} className="leading-normal">
                  {warning}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Provenance Records or Empty State */}
        {!hasProvenance ? (
          <p className="text-body-sm italic text-[var(--color-text-muted)]">
            No provenance records available.
          </p>
        ) : (
          <div className="space-y-3">
            <p className="text-body-xs font-bold uppercase tracking-wider text-[var(--color-text-muted)]">
              Provenance Records ({provenance.length}):
            </p>
            <ul className="space-y-3">
              {provenance.map((record, index) => (
                <li
                  key={`${record.sourceSnapshotId}-${index}`}
                  className="rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface)] p-3 text-body-xs shadow-subtle"
                >
                  <dl className="grid grid-cols-1 gap-x-4 gap-y-2 sm:grid-cols-2">
                    <div className="sm:col-span-2">
                      <dt className="font-medium text-[var(--color-text-muted)]">Source URL:</dt>
                      <dd className="mt-0.5 break-all">
                        <a
                          href={record.sourceUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 font-mono text-[var(--color-accent)] hover:underline focus-visible:outline-2 focus-visible:outline-[var(--color-focus)] focus-visible:outline-offset-2"
                        >
                          <span>{record.sourceUrl}</span>
                          <span aria-hidden="true">↗</span>
                          <span className="sr-only"> (opens external source in new tab)</span>
                        </a>
                      </dd>
                    </div>

                    <div>
                      <dt className="font-medium text-[var(--color-text-muted)]">Snapshot ID:</dt>
                      <dd className="break-all font-mono text-[var(--color-text)]">
                        <code>{record.sourceSnapshotId}</code>
                      </dd>
                    </div>

                    <div>
                      <dt className="font-medium text-[var(--color-text-muted)]">Verification State:</dt>
                      <dd className="font-semibold capitalize text-[var(--color-heading)]">
                        {record.verification}
                      </dd>
                    </div>

                    <div className="sm:col-span-2">
                      <dt className="font-medium text-[var(--color-text-muted)]">Source SHA-256:</dt>
                      <dd className="break-all font-mono text-[var(--color-text)]">
                        <code>{record.sourceSha256}</code>
                      </dd>
                    </div>

                    <div>
                      <dt className="font-medium text-[var(--color-text-muted)]">Extracted At:</dt>
                      <dd className="text-[var(--color-text)]">
                        <time dateTime={record.extractedAt}>{record.extractedAt}</time>
                      </dd>
                    </div>

                    <div>
                      <dt className="font-medium text-[var(--color-text-muted)]">Extractor:</dt>
                      <dd className="font-mono text-[var(--color-text)]">
                        <code>
                          {record.extractorId}@{record.extractorVersion}
                        </code>
                      </dd>
                    </div>
                  </dl>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </details>
  );
}

export default ReviewModePanel;

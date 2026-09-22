import type { Document } from "@/lib/content/types";

export interface DocumentListProps {
  readonly documents: readonly Document[];
  readonly title?: string;
  readonly headingLevel?: "h2" | "h3" | "h4";
  readonly className?: string;
}

/**
 * Format a byte size number into human-readable string (B, KB, MB, GB).
 * Pure helper without external dependencies.
 */
export function formatByteSize(bytes?: number): string | null {
  if (bytes == null || isNaN(bytes) || bytes < 0) {
    return null;
  }
  if (bytes === 0) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  const unitIndex = Math.min(i, units.length - 1);
  const size = bytes / Math.pow(1024, unitIndex);
  const formatted = size < 10 && unitIndex > 0 ? size.toFixed(1) : Math.round(size).toString();
  return `${formatted} ${units[unitIndex]}`;
}

/**
 * Normalize and format MIME types into human-friendly format labels.
 * Does not assume all documents are PDFs.
 */
export function formatMimeType(mimeType?: string): string | null {
  if (!mimeType) return null;
  const lower = mimeType.toLowerCase();
  if (lower === "application/pdf") return "PDF";
  if (lower.includes("wordprocessingml") || lower.includes("msword")) return "DOC";
  if (lower.includes("spreadsheetml") || lower.includes("ms-excel")) return "XLS";
  if (lower.includes("presentationml") || lower.includes("powerpoint")) return "PPT";
  if (lower.includes("text/plain")) return "TXT";
  if (lower.includes("text/csv")) return "CSV";
  if (lower.includes("application/zip")) return "ZIP";
  const parts = mimeType.split("/");
  return parts.length > 1 ? parts[1].toUpperCase() : mimeType.toUpperCase();
}

/**
 * Reusable document list presentation primitive (WEB-009).
 *
 * Reuses the existing Document entity type from lib/content/types.
 * Renders an accessible list of document attachments with:
 * - Direct link to originalUrl with safe target="_blank" and rel="noopener noreferrer"
 * - Optional MIME type, byte size, publication date, and archive status
 * - Explicit textual indicators for external files and statuses
 * - No assumption that all documents are PDFs
 * - No network fetching, data fetching, or ContentRepository interaction
 *
 * This is a pure Server Component without client-side state.
 */
export function DocumentList({
  documents,
  title,
  headingLevel = "h2",
  className = "",
}: DocumentListProps) {
  if (!documents || documents.length === 0) {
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
        {documents.map((doc) => {
          const mimeLabel = formatMimeType(doc.mimeType);
          const sizeLabel = formatByteSize(doc.byteSize);
          const hasMeta = Boolean(mimeLabel || sizeLabel || doc.publishedDate || doc.archiveStatus);

          return (
            <li key={doc.id} className="p-4">
              <div className="flex flex-col gap-1.5 sm:flex-row sm:items-baseline sm:justify-between">
                <div className="space-y-1">
                  <a
                    href={doc.originalUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 font-medium text-[var(--color-accent)] hover:text-[var(--color-accent-hover)] hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-focus)]"
                  >
                    <span>{doc.title}</span>
                    <span aria-hidden="true" className="text-body-xs font-normal">
                      ↗
                    </span>
                    <span className="sr-only"> (opens document in new tab)</span>
                  </a>
                  {doc.summary && (
                    <p className="text-body-sm text-[var(--color-text-muted)]">
                      {doc.summary}
                    </p>
                  )}
                </div>

                {hasMeta && (
                  <div className="flex flex-wrap items-center gap-2 text-body-xs text-[var(--color-text-muted)]">
                    {mimeLabel && (
                      <span className="rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface-muted)] px-1.5 py-0.5 font-semibold text-[var(--color-text)]">
                        {mimeLabel}
                      </span>
                    )}
                    {sizeLabel && <span>{sizeLabel}</span>}
                    {doc.publishedDate && (
                      <span>
                        <span className="sr-only">Published: </span>
                        {doc.publishedDate}
                      </span>
                    )}
                    {doc.archiveStatus && doc.archiveStatus !== "current" && (
                      <span className="rounded-[var(--radius-pill)] border border-[var(--color-border-strong)] bg-[var(--color-surface-muted)] px-2 py-0.5 font-medium text-[var(--color-text)]">
                        <span className="sr-only">Archive Status: </span>
                        {doc.archiveStatus === "archive" ? "Archived" : "Under Review"}
                      </span>
                    )}
                  </div>
                )}
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

export default DocumentList;

import Link from "next/link";
import type { Notice } from "@/lib/content/types";

export interface LatestNoticesProps {
  readonly notices: readonly Notice[];
}

function formatNoticeDate(isoDate: string): string {
  try {
    const d = new Date(isoDate);
    if (isNaN(d.getTime())) return isoDate;
    return d.toLocaleDateString("en-US", {
      timeZone: "UTC",
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  } catch {
    return isoDate;
  }
}

export function LatestNotices({ notices }: LatestNoticesProps) {
  return (
    <section aria-labelledby="latest-notices-heading" className="space-y-4">
      <div className="flex items-baseline justify-between gap-2 border-b border-[var(--color-border)] pb-3">
        <div>
          <h2
            id="latest-notices-heading"
            className="text-xl font-bold tracking-tight text-[var(--color-heading)] sm:text-2xl"
          >
            Latest Notices
          </h2>
          <p className="mt-1 text-sm text-[var(--color-text-muted)]">
            Official announcements and circulars.
          </p>
        </div>
        <Link
          href="/notices"
          className="text-sm font-semibold text-[var(--color-accent)] hover:underline inline-flex items-center gap-1 focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
        >
          View all notices &rarr;
        </Link>
      </div>

      {notices.length === 0 ? (
        <p className="text-sm text-[var(--color-text-muted)] py-4">
          No current notices available.
        </p>
      ) : (
        <ul className="space-y-3" role="list">
          {notices.map((notice) => (
            <li key={notice.id}>
              <Link
                href="/notices"
                className="group block rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4 shadow-subtle transition-colors hover:border-[var(--color-border-strong)] hover:bg-[var(--color-surface-muted)] focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
              >
                <div className="flex flex-col gap-1">
                  {notice.publishedAt && (
                    <time
                      dateTime={notice.publishedAt}
                      className="text-xs font-medium text-[var(--color-text-muted)]"
                    >
                      {formatNoticeDate(notice.publishedAt)}
                    </time>
                  )}
                  <h3 className="text-sm font-semibold text-[var(--color-heading)] group-hover:text-[var(--color-accent)] transition-colors">
                    {notice.title}
                  </h3>
                  {notice.summary && (
                    <p className="text-xs leading-relaxed text-[var(--color-text-muted)] mt-1">
                      {notice.summary}
                    </p>
                  )}
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

import Link from "next/link";
import type { Event } from "@/lib/content/types";

export interface UpcomingEventsProps {
  readonly events: readonly Event[];
}

function formatEventDate(isoDate: string): string {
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

export function UpcomingEvents({ events }: UpcomingEventsProps) {
  return (
    <section aria-labelledby="upcoming-events-heading" className="space-y-4">
      <div className="flex items-baseline justify-between gap-2 border-b border-[var(--color-border)] pb-3">
        <div>
          <h2
            id="upcoming-events-heading"
            className="text-xl font-bold tracking-tight text-[var(--color-heading)] sm:text-2xl"
          >
            Upcoming Events
          </h2>
          <p className="mt-1 text-sm text-[var(--color-text-muted)]">
            Academic symposiums, seminars, and workshops.
          </p>
        </div>
        <Link
          href="/events"
          className="text-sm font-semibold text-[var(--color-accent)] hover:underline inline-flex items-center gap-1 focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
        >
          View all events &rarr;
        </Link>
      </div>

      {events.length === 0 ? (
        <p className="text-sm text-[var(--color-text-muted)] py-4">
          No upcoming events scheduled.
        </p>
      ) : (
        <ul className="space-y-3" role="list">
          {events.map((event) => (
            <li key={event.id}>
              <Link
                href="/events"
                className="group block rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4 shadow-subtle transition-colors hover:border-[var(--color-border-strong)] hover:bg-[var(--color-surface-muted)] focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
              >
                <div className="flex flex-col gap-1">
                  {event.startsAt && (
                    <time
                      dateTime={event.startsAt}
                      className="text-xs font-semibold uppercase tracking-wider text-[var(--color-accent)]"
                    >
                      {formatEventDate(event.startsAt)}
                    </time>
                  )}
                  <h3 className="text-sm font-semibold text-[var(--color-heading)] group-hover:text-[var(--color-accent)] transition-colors">
                    {event.title}
                  </h3>
                  {event.summary && (
                    <p className="text-xs leading-relaxed text-[var(--color-text-muted)] mt-1">
                      {event.summary}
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

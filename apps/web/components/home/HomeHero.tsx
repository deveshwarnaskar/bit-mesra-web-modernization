import Link from "next/link";
import type { SiteSettings } from "@/lib/content/types";

export interface HomeHeroProps {
  readonly siteSettings: SiteSettings;
}

export function HomeHero({ siteSettings }: HomeHeroProps) {
  return (
    <section aria-labelledby="hero-title" className="space-y-4">
      <div>
        <span className="inline-flex items-center rounded-[var(--radius-sm)] border border-[var(--color-border)] bg-[var(--color-surface-muted)] px-2.5 py-1 text-xs font-semibold uppercase tracking-wider text-[var(--color-accent)]">
          {siteSettings.prototypeLabel}
        </span>
      </div>
      <h1
        id="hero-title"
        className="text-3xl font-bold tracking-tight text-[var(--color-heading)] sm:text-4xl lg:text-5xl"
      >
        {siteSettings.siteName}
      </h1>
      <p className="max-w-3xl text-base leading-relaxed text-[var(--color-text-muted)] sm:text-lg">
        This platform is a public-information web modernization prototype
        demonstrating an accessible, structured institutional architecture using
        synthetic data.
      </p>
      <div className="flex flex-wrap gap-4 pt-2">
        <Link
          href="/academics"
          className="inline-flex items-center justify-center rounded-[var(--radius-md)] bg-[var(--color-accent)] px-5 py-2.5 text-sm font-medium text-[var(--color-accent-contrast)] shadow-subtle transition-colors hover:bg-[var(--color-accent-hover)] focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
        >
          Browse Academics
        </Link>
        <Link
          href="/notices"
          className="inline-flex items-center justify-center rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] px-5 py-2.5 text-sm font-medium text-[var(--color-text)] shadow-subtle transition-colors hover:bg-[var(--color-surface-muted)] focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2"
        >
          Notices
        </Link>
      </div>
    </section>
  );
}

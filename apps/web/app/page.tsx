export default function HomePage() {
  return (
    <div className="space-y-8">
      <section className="space-y-3">
        <p className="text-xs font-semibold uppercase tracking-wider text-blue-700">
          Task WEB-001 Foundation
        </p>
        <h1 className="text-3xl font-bold tracking-tight sm:text-4xl text-neutral-900">
          BIT Mesra modernization prototype — application foundation
        </h1>
        <p className="text-base text-neutral-700 max-w-3xl leading-relaxed">
          This is the clean frontend application foundation for the BIT Mesra public web modernization prototype.
          It establishes the App Router baseline, strict TypeScript compilation, Tailwind CSS styling,
          and accessibility landmarks.
        </p>
      </section>

      <section className="p-6 bg-white border border-neutral-200 rounded-lg shadow-sm space-y-4">
        <h2 className="text-lg font-semibold text-neutral-900">
          Architectural Boundaries &amp; Status
        </h2>
        <ul className="space-y-2 text-sm text-neutral-700 list-disc list-inside">
          <li>
            <strong>Server Components by Default:</strong> All pages and layouts execute server-side; client components are reserved strictly for interactive elements.
          </li>
          <li>
            <strong>Zero Hard-coded Institutional Facts:</strong> Component code does not contain hard-coded facts or scraped source HTML.
          </li>
          <li>
            <strong>ContentRepository Decoupling:</strong> Content will be retrieved exclusively through a typed repository interface in upcoming tasks.
          </li>
          <li>
            <strong>Protected Systems Separation:</strong> Transactional systems, ERP, student/staff portals, grades, and credentials remain separate and external.
          </li>
          <li>
            <strong>Accessibility Baseline:</strong> Proper HTML document language, keyboard skip link, landmark regions, and WCAG AA contrast targets established.
          </li>
        </ul>
      </section>

      <section className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="p-5 bg-white border border-neutral-200 rounded-lg">
          <h3 className="text-sm font-semibold text-neutral-900 mb-1">Active Deliverables</h3>
          <p className="text-xs text-neutral-700">
            Next.js App Router, React, strict TypeScript, Tailwind CSS, ESLint, and pnpm build scripts configured and verified.
          </p>
        </div>
        <div className="p-5 bg-white border border-neutral-200 rounded-lg">
          <h3 className="text-sm font-semibold text-neutral-900 mb-1">Upcoming Milestone (WEB-002)</h3>
          <p className="text-xs text-neutral-700">
            Route shells for prospective public navigation families: admissions, academics, departments, research, notices, and events.
          </p>
        </div>
      </section>
    </div>
  );
}

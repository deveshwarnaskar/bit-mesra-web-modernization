interface RouteShellProps {
  eyebrow?: string;
  title: string;
  description: string;
}

export function RouteShell({
  eyebrow = "Prototype Route Shell",
  title,
  description,
}: RouteShellProps) {
  return (
    <article className="space-y-6">
      <header className="space-y-3">
        {eyebrow && (
          <p className="text-xs font-semibold uppercase tracking-wider text-blue-700">
            {eyebrow}
          </p>
        )}
        <h1 className="text-3xl font-bold tracking-tight text-neutral-900 sm:text-4xl">
          {title}
        </h1>
        <p className="text-base text-neutral-700 max-w-3xl leading-relaxed">
          {description}
        </p>
      </header>

      <section
        aria-label="Route integration status"
        className="p-6 bg-white border border-neutral-200 rounded-lg shadow-sm space-y-3"
      >
        <h2 className="text-sm font-semibold uppercase tracking-wider text-neutral-700">
          Content Integration Status
        </h2>
        <p className="text-sm text-neutral-600 leading-relaxed">
          Prototype route — verified institutional content will be supplied through the project content repository.
          Public data snapshots will be integrated in subsequent milestones while protected transactional services remain separate.
        </p>
      </section>
    </article>
  );
}

export default RouteShell;

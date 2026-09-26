export function PrototypeTrustNotice() {
  return (
    <section
      aria-labelledby="trust-notice-heading"
      className="rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface-muted)] p-6 shadow-subtle space-y-3"
    >
      <div className="flex items-center gap-2">
        <span className="inline-flex items-center rounded-[var(--radius-sm)] border border-[var(--color-border-strong)] bg-[var(--color-surface)] px-2 py-0.5 text-xs font-bold uppercase tracking-wider text-[var(--color-text-muted)]">
          Prototype Disclosure
        </span>
        <h2
          id="trust-notice-heading"
          className="text-base font-bold text-[var(--color-heading)]"
        >
          Prototype Status &amp; Data Notice
        </h2>
      </div>

      <div className="space-y-2 text-xs leading-relaxed text-[var(--color-text-muted)]">
        <p>
          <strong>Synthetic Fixture Data:</strong> This platform is an independent
          modernization prototype. All institutional information, programs,
          events, and announcements displayed across this demonstration are
          synthetic fixture data designed for information architecture evaluation.
        </p>
        <p>
          <strong>Protected Systems Separation:</strong> This prototype does not
          connect to, host, or duplicate protected institutional systems,
          including student or staff ERP portals, grade tracking, transactional fee
          services, or internal authentication mechanisms.
        </p>
        <p>
          <strong>Verified Source Replacement:</strong> Synthetic fixtures will be
          systematically replaced by verified public content extracted from
          official BIT Mesra public domains only after deterministic crawler
          discovery, snapshot extraction, and audit verification milestones are
          complete.
        </p>
      </div>
    </section>
  );
}

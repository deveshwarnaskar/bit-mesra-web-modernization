import { SiteContainer } from "./SiteContainer";

export function SiteFooter() {
  return (
    <footer className="border-t border-[var(--color-border)] bg-[var(--color-surface)] py-6 sm:py-8 text-center text-body-xs text-[var(--color-text-muted)]">
      <SiteContainer>
        <div className="space-y-1.5">
          <p>
            BIT Mesra Public Web Modernization Prototype. Independent architecture baseline.
          </p>
          <p>
            Protected transactional services (ERP, student accounts, fee portals) remain external.
          </p>
        </div>
      </SiteContainer>
    </footer>
  );
}

export default SiteFooter;

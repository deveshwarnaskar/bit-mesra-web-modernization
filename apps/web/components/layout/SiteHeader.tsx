import Link from "next/link";
import { SiteContainer } from "./SiteContainer";
import { DesktopNavigation } from "@/components/navigation/DesktopNavigation";
import { MobileNavigation } from "@/components/navigation/MobileNavigation";

export function SiteHeader() {
  return (
    <header className="border-b border-[var(--color-border)] bg-[var(--color-surface)]">
      <SiteContainer>
        <div className="flex flex-col">
          <div className="flex items-center justify-between py-3.5 sm:py-4">
            <div className="flex items-center gap-3">
              <Link
                href="/"
                className="text-body-md font-semibold tracking-tight text-[var(--color-heading)] hover:text-[var(--color-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-focus)] focus-visible:outline-offset-2 rounded-token-sm transition-colors"
              >
                BIT Mesra Web Modernization
              </Link>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-body-xs font-medium px-2.5 py-1 rounded-token-sm bg-[var(--color-surface-muted)] text-[var(--color-text-muted)] border border-[var(--color-border)]">
                Unofficial Prototype
              </span>
              <MobileNavigation />
            </div>
          </div>
          <DesktopNavigation />
        </div>
      </SiteContainer>
    </header>
  );
}

export default SiteHeader;

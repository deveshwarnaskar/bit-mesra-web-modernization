import Link from "next/link";
import { PRIMARY_NAV_ITEMS, UTILITY_NAV_ITEMS } from "@/lib/navigation";

export function DesktopNavigation() {
  return (
    <nav
      aria-label="Primary navigation"
      className="hidden lg:flex items-center justify-between border-t border-[var(--color-border)] py-2"
    >
      <ul className="flex items-center gap-1 xl:gap-2 flex-wrap">
        {PRIMARY_NAV_ITEMS.map((item) => (
          <li key={item.href}>
            <Link
              href={item.href}
              className="px-3 py-1.5 text-body-sm font-medium text-[var(--color-text)] hover:text-[var(--color-accent)] hover:bg-[var(--color-surface-muted)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-focus)] focus-visible:outline-offset-2 rounded-token-sm transition-colors"
            >
              {item.label}
            </Link>
          </li>
        ))}
      </ul>
      <ul className="flex items-center gap-1 xl:gap-2">
        {UTILITY_NAV_ITEMS.map((item) => (
          <li key={item.href}>
            <Link
              href={item.href}
              className="px-2.5 py-1.5 text-body-xs font-medium text-[var(--color-text-muted)] hover:text-[var(--color-heading)] hover:bg-[var(--color-surface-muted)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-focus)] focus-visible:outline-offset-2 rounded-token-sm transition-colors"
            >
              {item.label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

export default DesktopNavigation;

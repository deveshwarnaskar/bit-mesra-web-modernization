import type { Metadata } from "next";
import "./globals.css";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { SiteContainer } from "@/components/layout/SiteContainer";

export const metadata: Metadata = {
  title: "BIT Mesra Modernization Prototype — Application Foundation",
  description: "Public website modernization prototype foundation for Birla Institute of Technology, Mesra. Unofficial research prototype.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen flex flex-col bg-[var(--color-page)] text-[var(--color-text)]">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-50 focus:px-4 focus:py-2 focus:bg-[var(--color-surface)] focus:text-[var(--color-heading)] focus:font-semibold focus:shadow-raised focus:outline focus:outline-2 focus:outline-[var(--color-focus)] focus:outline-offset-2 focus:rounded-token-md"
        >
          Skip to main content
        </a>
        <SiteHeader />
        <main id="main-content" className="flex-1 py-8 sm:py-12">
          <SiteContainer>
            {children}
          </SiteContainer>
        </main>
        <SiteFooter />
      </body>
    </html>
  );
}

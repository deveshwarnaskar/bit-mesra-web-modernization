import type { Metadata } from "next";
import "./globals.css";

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
      <body className="min-h-screen flex flex-col bg-neutral-50 text-neutral-900 antialiased font-sans">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-50 focus:px-4 focus:py-2 focus:bg-white focus:text-neutral-900 focus:font-semibold focus:shadow-lg focus:ring-2 focus:ring-blue-600 focus:rounded-md"
        >
          Skip to main content
        </a>
        <header role="banner" className="border-b border-neutral-200 bg-white">
          <div className="max-w-5xl mx-auto px-4 py-3 sm:px-6 flex items-center justify-between">
            <span className="text-sm font-semibold tracking-tight text-neutral-900">
              BIT Mesra Web Modernization
            </span>
            <span className="text-xs font-medium px-2 py-1 bg-neutral-100 text-neutral-700 rounded border border-neutral-300">
              Unofficial Prototype — Foundation
            </span>
          </div>
        </header>
        <main id="main-content" className="flex-1 max-w-5xl w-full mx-auto px-4 py-8 sm:px-6 sm:py-12">
          {children}
        </main>
        <footer role="contentinfo" className="border-t border-neutral-200 bg-white py-6 text-center text-xs text-neutral-600">
          <div className="max-w-5xl mx-auto px-4">
            <p>
              BIT Mesra Public Web Modernization Prototype. Independent architecture baseline.
            </p>
            <p className="mt-1 text-neutral-600">
              Protected transactional services (ERP, student accounts, fee portals) remain external.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}

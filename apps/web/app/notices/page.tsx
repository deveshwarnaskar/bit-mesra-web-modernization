import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Notices | BIT Mesra Modernization Prototype",
  description: "Prototype route shell for institutional notices and circulars. Awaiting verified public institutional content.",
};

export default function NoticesPage() {
  return (
    <RouteShell
      title="Notices & Circulars"
      description="Prototype route shell for official institute announcements, circulars, and public notifications."
    />
  );
}

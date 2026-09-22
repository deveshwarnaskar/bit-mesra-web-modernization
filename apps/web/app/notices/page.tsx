import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Notices | BIT Mesra Modernization Prototype",
  description: "Prototype route for verified public notices and announcements. Content pending integration.",
};

export default function NoticesPage() {
  return (
    <RouteShell
      title="Notices & Circulars"
      description="Prototype route for verified public notices and announcements. Content pending integration."
    />
  );
}

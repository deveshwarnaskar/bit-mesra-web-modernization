import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Events | BIT Mesra Modernization Prototype",
  description: "Prototype route shell for institutional events and seminars. Awaiting verified public institutional content.",
};

export default function EventsPage() {
  return (
    <RouteShell
      title="Events & Seminars"
      description="Prototype route shell for academic conferences, institute workshops, cultural fests, and guest lectures."
    />
  );
}

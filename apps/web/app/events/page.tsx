import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Events | BIT Mesra Modernization Prototype",
  description: "Prototype route for verified public event information. Content pending integration.",
};

export default function EventsPage() {
  return (
    <RouteShell
      title="Events"
      description="Prototype route for verified public event information. Content pending integration."
    />
  );
}

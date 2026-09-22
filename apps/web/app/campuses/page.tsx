import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Campuses | BIT Mesra Modernization Prototype",
  description: "Prototype route for verified public campus information. Content pending integration.",
};

export default function CampusesPage() {
  return (
    <RouteShell
      title="Campuses"
      description="Prototype route for verified public campus information. Content pending integration."
    />
  );
}

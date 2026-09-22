import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Placements | BIT Mesra Modernization Prototype",
  description: "Prototype route for verified public placement and career-services information. Content pending integration.",
};

export default function PlacementsPage() {
  return (
    <RouteShell
      title="Training & Placements"
      description="Prototype route for verified public placement and career-services information. Content pending integration."
    />
  );
}

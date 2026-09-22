import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Campuses | BIT Mesra Modernization Prototype",
  description: "Prototype route shell for main and extension campuses. Awaiting verified public institutional content.",
};

export default function CampusesPage() {
  return (
    <RouteShell
      title="Campuses"
      description="Prototype route shell for the main Mesra campus and official extension centres across regions."
    />
  );
}

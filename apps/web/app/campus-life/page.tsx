import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Campus Life | BIT Mesra Modernization Prototype",
  description: "Prototype route shell for campus facilities and student life. Awaiting verified public institutional content.",
};

export default function CampusLifePage() {
  return (
    <RouteShell
      title="Campus Life"
      description="Prototype route shell for campus residential amenities, student activities, sports, and cultural clubs."
    />
  );
}

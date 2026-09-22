import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Placements | BIT Mesra Modernization Prototype",
  description: "Prototype route shell for training and placement overview. Awaiting verified public institutional content.",
};

export default function PlacementsPage() {
  return (
    <RouteShell
      title="Training & Placements"
      description="Prototype route shell for corporate relations, campus recruitment drives, and student career services."
    />
  );
}

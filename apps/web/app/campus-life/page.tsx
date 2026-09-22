import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Campus Life | BIT Mesra Modernization Prototype",
  description: "Prototype route for verified public campus-life information. Content pending integration.",
};

export default function CampusLifePage() {
  return (
    <RouteShell
      title="Campus Life"
      description="Prototype route for verified public campus-life information. Content pending integration."
    />
  );
}

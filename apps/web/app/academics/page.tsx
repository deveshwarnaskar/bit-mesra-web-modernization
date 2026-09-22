import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Academics | BIT Mesra Modernization Prototype",
  description: "Prototype route for verified public academic information. Content pending integration.",
};

export default function AcademicsPage() {
  return (
    <RouteShell
      title="Academics"
      description="Prototype route for verified public academic information. Content pending integration."
    />
  );
}

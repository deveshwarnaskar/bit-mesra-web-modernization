import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Research | BIT Mesra Modernization Prototype",
  description: "Prototype route for verified public research information. Content pending integration.",
};

export default function ResearchPage() {
  return (
    <RouteShell
      title="Research & Innovation"
      description="Prototype route for verified public research information. Content pending integration."
    />
  );
}

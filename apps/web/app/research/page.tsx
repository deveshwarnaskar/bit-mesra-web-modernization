import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Research | BIT Mesra Modernization Prototype",
  description: "Prototype route shell for research initiatives and publications. Awaiting verified public institutional content.",
};

export default function ResearchPage() {
  return (
    <RouteShell
      title="Research & Innovation"
      description="Prototype route shell for sponsored research projects, research centres, publications, and innovation initiatives."
    />
  );
}

import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "About | BIT Mesra Modernization Prototype",
  description: "Prototype route shell for institute overview and governance. Awaiting verified public institutional content.",
};

export default function AboutPage() {
  return (
    <RouteShell
      title="About BIT Mesra"
      description="Prototype route shell for institute background, leadership, governance, and institutional structure."
    />
  );
}

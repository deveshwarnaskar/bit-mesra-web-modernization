import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "About | BIT Mesra Modernization Prototype",
  description: "Prototype route for verified public institutional information. Content pending integration.",
};

export default function AboutPage() {
  return (
    <RouteShell
      title="About BIT Mesra"
      description="Prototype route for verified public institutional information. Content pending integration."
    />
  );
}

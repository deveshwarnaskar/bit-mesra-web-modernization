import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Faculty | BIT Mesra Modernization Prototype",
  description: "Prototype route for verified public faculty information. Content pending integration.",
};

export default function FacultyPage() {
  return (
    <RouteShell
      title="Faculty Directory"
      description="Prototype route for verified public faculty information. Content pending integration."
    />
  );
}

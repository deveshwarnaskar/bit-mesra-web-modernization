import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Admissions | BIT Mesra Modernization Prototype",
  description: "Prototype route for verified public admissions information. Content pending integration.",
};

export default function AdmissionsPage() {
  return (
    <RouteShell
      title="Admissions"
      description="Prototype route for verified public admissions information. Content pending integration."
    />
  );
}

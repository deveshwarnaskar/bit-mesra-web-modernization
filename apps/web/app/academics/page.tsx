import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Academics | BIT Mesra Modernization Prototype",
  description: "Prototype route shell for academic departments and programmes. Awaiting verified public institutional content.",
};

export default function AcademicsPage() {
  return (
    <RouteShell
      title="Academics"
      description="Prototype route shell for academic departments, degree programmes, curriculum structures, and faculties."
    />
  );
}

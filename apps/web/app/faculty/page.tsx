import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Faculty | BIT Mesra Modernization Prototype",
  description: "Prototype route shell for faculty directory. Awaiting verified public institutional content.",
};

export default function FacultyPage() {
  return (
    <RouteShell
      title="Faculty Directory"
      description="Prototype route shell for public academic faculty profiles, departments, and research areas."
    />
  );
}

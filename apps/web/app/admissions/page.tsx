import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Admissions | BIT Mesra Modernization Prototype",
  description: "Prototype route shell for admissions information. Awaiting verified public institutional content.",
};

export default function AdmissionsPage() {
  return (
    <RouteShell
      title="Admissions"
      description="Prototype route shell for undergraduate, postgraduate, and doctoral admission guidelines and schedules."
    />
  );
}

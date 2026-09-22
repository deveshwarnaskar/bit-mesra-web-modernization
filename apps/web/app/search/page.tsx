import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Search | BIT Mesra Modernization Prototype",
  description: "Prototype route for the future public-content search experience. Search data pending integration.",
};

export default function SearchPage() {
  return (
    <RouteShell
      title="Site Search"
      description="Prototype route for the future public-content search experience. Search data pending integration."
    />
  );
}

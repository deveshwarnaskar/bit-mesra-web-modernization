import type { Metadata } from "next";
import { RouteShell } from "@/components/RouteShell";

export const metadata: Metadata = {
  title: "Search | BIT Mesra Modernization Prototype",
  description: "Prototype route shell for public site search. Awaiting verified public institutional content.",
};

export default function SearchPage() {
  return (
    <RouteShell
      title="Site Search"
      description="Prototype route shell for public content search, keyword discovery, and index navigation."
    />
  );
}

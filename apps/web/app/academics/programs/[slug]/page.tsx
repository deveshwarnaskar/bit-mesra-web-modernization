import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ProgramDetail } from "@/components/program";
import { FixtureContentRepository } from "@/lib/content/fixtures";
import { getProgramPageContent } from "@/lib/content/program";

interface ProgramPageProps {
  readonly params: Promise<{ slug: string }>;
}

export const dynamicParams = false;

export async function generateStaticParams() {
  const repository = new FixtureContentRepository();
  const programs = await repository.getPrograms();

  return programs.map((program) => ({
    slug: program.slug,
  }));
}

export async function generateMetadata({
  params,
}: ProgramPageProps): Promise<Metadata> {
  const { slug } = await params;
  const repository = new FixtureContentRepository();
  const program = await repository.getProgram(slug);

  if (!program) {
    return {
      title: "Programme not found | BIT Mesra Modernization Prototype",
    };
  }

  return {
    title: `${program.title} | BIT Mesra Modernization Prototype`,
    description:
      program.summary ??
      "Public academic programme information in the modernization prototype.",
  };
}

export default async function ProgramPage({
  params,
}: ProgramPageProps) {
  const { slug } = await params;
  const repository = new FixtureContentRepository();
  const content = await getProgramPageContent(repository, slug);

  if (!content) {
    notFound();
  }

  return <ProgramDetail content={content} />;
}

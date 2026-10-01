import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { DepartmentDetail } from "@/components/department";
import { FixtureContentRepository } from "@/lib/content/fixtures";
import { getDepartmentPageContent } from "@/lib/content/department";

interface DepartmentPageProps {
  readonly params: Promise<{ slug: string }>;
}

export const dynamicParams = false;

export async function generateStaticParams() {
  const repository = new FixtureContentRepository();
  const departments = await repository.getDepartments();

  return departments.map((department) => ({
    slug: department.slug,
  }));
}

export async function generateMetadata({
  params,
}: DepartmentPageProps): Promise<Metadata> {
  const { slug } = await params;
  const repository = new FixtureContentRepository();
  const department = await repository.getDepartment(slug);

  if (!department) {
    return {
      title: "Department not found | BIT Mesra Modernization Prototype",
    };
  }

  return {
    title: `${department.title} | BIT Mesra Modernization Prototype`,
    description:
      department.summary ??
      "Public academic department information in the modernization prototype.",
  };
}

export default async function DepartmentPage({
  params,
}: DepartmentPageProps) {
  const { slug } = await params;
  const repository = new FixtureContentRepository();
  const content = await getDepartmentPageContent(repository, slug);

  if (!content) {
    notFound();
  }

  return <DepartmentDetail content={content} />;
}

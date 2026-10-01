import Link from "next/link";
import {
  ContentSection,
  DocumentList,
  MetadataRow,
  PageHeader,
  RelatedLinks,
  SanitizedHtml,
} from "@/components/entity";
import { ReviewModePanel } from "@/features/review-mode";
import type { ProgramPageContent } from "@/lib/content/program";
import type { ProgramDegreeLevel } from "@/lib/content/types";

export interface ProgramDetailProps {
  readonly content: ProgramPageContent;
}

const DEGREE_LEVEL_LABELS: Readonly<Record<ProgramDegreeLevel, string>> = {
  ug: "Undergraduate",
  pg: "Postgraduate",
  phd: "PhD",
  diploma: "Diploma",
  integrated: "Integrated",
  certificate: "Certificate",
  other: "Other",
};

function formatStatus(status: string): string {
  switch (status) {
    case "current":
      return "Current";
    case "archive":
      return "Archived";
    case "review":
      return "Under review";
    default:
      return status;
  }
}

export function ProgramDetail({ content }: ProgramDetailProps) {
  const {
    program,
    departments,
    campuses,
    documents,
  } = content;

  const departmentLabel = departments
    .map((department) => department.title)
    .join(", ");
  const campusLabel = campuses.map((campus) => campus.title).join(", ");
  const orderedSections = [...program.contentSections].sort(
    (a, b) =>
      (a.order ?? Number.MAX_SAFE_INTEGER) -
      (b.order ?? Number.MAX_SAFE_INTEGER)
  );

  const sourceLinks = program.sourceLinks
    .filter((link) => {
      const href = link.url.trim();
      if (href.startsWith("/") && !href.startsWith("//")) {
        return true;
      }
      try {
        const protocol = new URL(href).protocol;
        return ["http:", "https:", "mailto:", "tel:"].includes(protocol);
      } catch {
        return false;
      }
    })
    .map((link) => ({
      label: link.label || link.text || link.title || link.url,
      href: link.url,
      description:
        link.kind === "document"
          ? "Source-linked document"
          : undefined,
    }));

  return (
    <article className="space-y-8">
      <nav aria-label="Breadcrumb">
        <Link
          href="/academics"
          className="text-body-sm font-medium text-[var(--color-accent)] hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-focus)]"
        >
          ← Back to Academics
        </Link>
      </nav>

      <PageHeader
        eyebrow="Academic Programme"
        title={program.title}
        summary={program.summary}
        status={formatStatus(program.status)}
      >
        <MetadataRow
          items={[
            ...(program.programCode
              ? [{ label: "Programme code", value: program.programCode }]
              : []),
            ...(program.degreeLevel
              ? [{
                  label: "Level",
                  value: DEGREE_LEVEL_LABELS[program.degreeLevel],
                }]
              : []),
            ...(program.duration
              ? [{ label: "Duration", value: program.duration }]
              : []),
            ...(program.intake != null
              ? [{ label: "Intake", value: program.intake }]
              : []),
            ...(departmentLabel
              ? [{ label: "Department", value: departmentLabel }]
              : []),
            ...(campusLabel
              ? [{ label: "Campus", value: campusLabel }]
              : []),
          ]}
        />
      </PageHeader>

      {orderedSections.length > 0 ? (
        orderedSections.map((section, index) => (
          <ContentSection
            key={section.anchor || `program-section-${index}`}
            heading={section.heading || section.sourceLabel || "Programme details"}
            id={section.anchor}
          >
            <SanitizedHtml html={section.bodyHtml} />
          </ContentSection>
        ))
      ) : (
        <ContentSection heading="Programme details" id="programme-details">
          <SanitizedHtml html={program.bodyHtml} />
        </ContentSection>
      )}

      {program.objectivesHtml && (
        <ContentSection heading="Objectives" id="objectives">
          <SanitizedHtml html={program.objectivesHtml} />
        </ContentSection>
      )}

      {program.outcomesHtml && (
        <ContentSection heading="Outcomes" id="outcomes">
          <SanitizedHtml html={program.outcomesHtml} />
        </ContentSection>
      )}

      {departments.length > 0 && (
        <ContentSection
          heading="Related departments"
          id="departments"
          description="Departments associated with this programme in the public content repository."
        >
          <ul className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {departments.map((department) => (
              <li key={department.id}>
                <Link
                  href={`/academics/departments/${department.slug}`}
                  className="block rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4 font-semibold text-[var(--color-heading)] hover:border-[var(--color-border-strong)] hover:text-[var(--color-accent)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-focus)]"
                >
                  {department.title}
                </Link>
              </li>
            ))}
          </ul>
        </ContentSection>
      )}

      {documents.length > 0 && (
        <ContentSection
          heading="Documents"
          id="documents"
          description="Public documents directly related to this programme."
        >
          <DocumentList documents={documents} headingLevel="h3" />
        </ContentSection>
      )}

      {sourceLinks.length > 0 && (
        <ContentSection
          heading="Source links"
          id="source-links"
          description="Links preserved from the normalized public programme source."
        >
          <RelatedLinks links={sourceLinks} headingLevel="h3" />
        </ContentSection>
      )}

      <ReviewModePanel
        entityId={program.id}
        entityType={program.entityType}
        contentStatus={program.status}
        provenance={program.provenance}
      />
    </article>
  );
}

export default ProgramDetail;

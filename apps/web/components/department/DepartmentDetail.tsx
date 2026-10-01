import Link from "next/link";
import {
  ContentSection,
  DocumentList,
  MetadataRow,
  PageHeader,
  SanitizedHtml,
} from "@/components/entity";
import { ReviewModePanel } from "@/features/review-mode";
import type { DepartmentPageContent } from "@/lib/content/department";

export interface DepartmentDetailProps {
  readonly content: DepartmentPageContent;
}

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

export function DepartmentDetail({ content }: DepartmentDetailProps) {
  const {
    department,
    campuses,
    programs,
    people,
    notices,
    documents,
  } = content;

  const campusLabel = campuses.map((campus) => campus.title).join(", ");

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
        eyebrow="Academic Department"
        title={department.title}
        summary={department.summary}
        status={formatStatus(department.status)}
      >
        <MetadataRow
          items={[
            ...(campusLabel
              ? [{ label: "Campus", value: campusLabel }]
              : []),
            { label: "Programmes", value: programs.length },
            { label: "People", value: people.length },
            { label: "Notices", value: notices.length },
            { label: "Documents", value: documents.length },
          ]}
        />
      </PageHeader>

      {department.bodyHtml && (
        <ContentSection heading="Department overview" id="overview">
          <SanitizedHtml html={department.bodyHtml} />
        </ContentSection>
      )}

      {programs.length > 0 && (
        <ContentSection
          heading="Related programmes"
          id="programmes"
          description="Programmes associated with this department in the public content repository."
        >
          <ul className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {programs.map((program) => (
              <li
                key={program.id}
                className="rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4"
              >
                <h3 className="font-semibold text-[var(--color-heading)]">
                  {program.title}
                </h3>
                {program.summary && (
                  <p className="mt-1 text-body-sm text-[var(--color-text-muted)]">
                    {program.summary}
                  </p>
                )}
              </li>
            ))}
          </ul>
        </ContentSection>
      )}

      {people.length > 0 && (
        <ContentSection
          heading="People"
          id="people"
          description="Public people records associated with this department."
        >
          <ul className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {people.map((person) => (
              <li
                key={person.id}
                className="rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)] p-4"
              >
                <h3 className="font-semibold text-[var(--color-heading)]">
                  {person.title}
                </h3>
                {person.summary && (
                  <p className="mt-1 text-body-sm text-[var(--color-text-muted)]">
                    {person.summary}
                  </p>
                )}
              </li>
            ))}
          </ul>
        </ContentSection>
      )}

      {notices.length > 0 && (
        <ContentSection
          heading="Department notices"
          id="notices"
          description="Public notices linked to this department."
        >
          <ul className="divide-y divide-[var(--color-border)] rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-surface)]">
            {notices.map((notice) => (
              <li key={notice.id} className="space-y-1 p-4">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <h3 className="font-semibold text-[var(--color-heading)]">
                    {notice.title}
                  </h3>
                  <span className="text-body-xs capitalize text-[var(--color-text-muted)]">
                    {formatStatus(notice.status)}
                  </span>
                </div>
                {notice.publishedAt && (
                  <time
                    dateTime={notice.publishedAt}
                    className="block text-body-xs text-[var(--color-text-muted)]"
                  >
                    {new Date(notice.publishedAt).toLocaleDateString("en-IN", {
                      year: "numeric",
                      month: "short",
                      day: "numeric",
                      timeZone: "UTC",
                    })}
                  </time>
                )}
                {notice.summary && (
                  <p className="text-body-sm text-[var(--color-text-muted)]">
                    {notice.summary}
                  </p>
                )}
              </li>
            ))}
          </ul>
        </ContentSection>
      )}

      {documents.length > 0 && (
        <ContentSection
          heading="Documents"
          id="documents"
          description="Public documents directly related to this department."
        >
          <DocumentList documents={documents} headingLevel="h3" />
        </ContentSection>
      )}

      <ReviewModePanel
        entityId={department.id}
        entityType={department.entityType}
        contentStatus={department.status}
        provenance={department.provenance}
      />
    </article>
  );
}

export default DepartmentDetail;

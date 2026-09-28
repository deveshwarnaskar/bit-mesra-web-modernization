import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import { openPublicUrl } from "../config/publicExternalLinks";
import type {
  GenericPublicPagePresentationModel,
  ResolvedDocumentReference,
} from "./publicInformationModel";

export interface GenericPublicPageProps {
  readonly page: GenericPublicPagePresentationModel;
  readonly documents?: readonly ResolvedDocumentReference[];
}

export function GenericPublicPage({ page, documents }: GenericPublicPageProps) {
  const hasBreadcrumbs = page.breadcrumbs && page.breadcrumbs.length > 0;
  const hasSourceLinks = page.sourceLinks && page.sourceLinks.length > 0;
  const hasDocuments = documents && documents.length > 0;

  return (
    <View style={styles.container}>
      {hasBreadcrumbs ? (
        <View style={styles.breadcrumbsContainer} accessibilityRole="text">
          <Text style={styles.breadcrumbsText}>
            {page.breadcrumbs.map((crumb) => crumb.label).join(" › ")}
          </Text>
        </View>
      ) : null}

      <Text accessibilityRole="header" style={styles.title}>
        {page.title}
      </Text>

      {page.summary ? (
        <Text style={styles.summary}>{page.summary}</Text>
      ) : null}

      <View style={styles.contentSection}>
        <Text style={styles.sourceCopyText}>{page.sourceCopyText}</Text>
      </View>

      {hasDocuments ? (
        <View style={styles.section}>
          <Text style={styles.sectionHeading}>Official Documents & Publications</Text>
          <View style={styles.list}>
            {documents.map((doc) => (
              <View key={doc.id} style={styles.documentItem}>
                <Text style={styles.documentTitle}>{doc.title || doc.id}</Text>
                {doc.originalUrl ? (
                  <Pressable
                    accessibilityRole="link"
                    accessibilityLabel={`Open document: ${doc.title || doc.id}`}
                    onPress={() => void openPublicUrl(doc.originalUrl)}
                  >
                    <Text style={styles.linkText}>View document ({doc.filename || "file"}) →</Text>
                  </Pressable>
                ) : (
                  <Text style={styles.documentMeta}>Document record id: {doc.id}</Text>
                )}
              </View>
            ))}
          </View>
        </View>
      ) : null}

      {hasSourceLinks ? (
        <View style={styles.section}>
          <Text style={styles.sectionHeading}>Related Public Resources</Text>
          <View style={styles.list}>
            {page.sourceLinks.map((link, idx) => (
              <Pressable
                key={`${link.url}-${idx}`}
                accessibilityRole="link"
                accessibilityLabel={`Open source resource: ${link.label || link.text || link.url}`}
                onPress={() => void openPublicUrl(link.url)}
                style={styles.sourceLinkItem}
              >
                <Text style={styles.linkText}>
                  {link.label || link.text || link.title || link.url} ↗
                </Text>
              </Pressable>
            ))}
          </View>
        </View>
      ) : null}

      <View style={styles.provenanceContainer}>
        <Text style={styles.provenanceText}>
          Verified repository records: {page.provenanceCount} source disclosures
        </Text>
        {page.sourcePath ? (
          <Text style={styles.sourcePathText}>Canonical path: {page.sourcePath}</Text>
        ) : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: theme.spacing.md,
  },
  breadcrumbsContainer: {
    paddingVertical: theme.spacing.xs,
  },
  breadcrumbsText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
  title: {
    ...theme.typography.title,
    color: theme.colors.heading,
  },
  summary: {
    ...theme.typography.body,
    fontWeight: "500",
    color: theme.colors.textMuted,
    lineHeight: 22,
  },
  contentSection: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
  },
  sourceCopyText: {
    ...theme.typography.body,
    color: theme.colors.text,
    lineHeight: 24,
  },
  section: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.sm,
  },
  sectionHeading: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
  },
  list: {
    gap: theme.spacing.sm,
  },
  documentItem: {
    paddingVertical: theme.spacing.xs,
    borderBottomWidth: 1,
    borderBottomColor: theme.colors.border,
    gap: 2,
  },
  documentTitle: {
    ...theme.typography.cardTitle,
    fontSize: 15,
    color: theme.colors.heading,
  },
  documentMeta: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
  sourceLinkItem: {
    paddingVertical: theme.spacing.xs,
  },
  linkText: {
    ...theme.typography.body,
    fontSize: 14,
    color: theme.colors.accent,
    fontWeight: "600",
    textDecorationLine: "underline",
  },
  provenanceContainer: {
    paddingVertical: theme.spacing.sm,
    borderTopWidth: 1,
    borderTopColor: theme.colors.border,
    gap: 2,
  },
  provenanceText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
    fontStyle: "italic",
  },
  sourcePathText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
    fontSize: 11,
  },
});

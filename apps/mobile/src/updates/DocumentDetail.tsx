import { Pressable, StyleSheet, Text, View } from "react-native";
import { openPublicUrl } from "../config/publicExternalLinks";
import { theme } from "../theme";
import type { DocumentPresentationModel } from "./updatesModel";

interface DocumentDetailProps {
  readonly document: DocumentPresentationModel;
  readonly onBack: () => void;
}

export function DocumentDetail({ document, onBack }: DocumentDetailProps) {
  return (
    <View style={styles.container}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Back to documents list"
        onPress={onBack}
        style={({ pressed }) => [
          styles.backButton,
          pressed && styles.backButtonPressed,
        ]}
      >
        <Text style={styles.backButtonText}>← Back to Documents</Text>
      </Pressable>

      <View style={styles.card}>
        <Text style={styles.eyebrow}>
          {document.mimeType || "PUBLIC DOCUMENT"}
        </Text>
        <Text accessibilityRole="header" style={styles.title}>
          {document.title}
        </Text>

        {document.summary ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Summary</Text>
            <Text style={styles.summaryText}>{document.summary}</Text>
          </View>
        ) : null}

        <View style={styles.section}>
          <Text style={styles.sectionHeading}>File Handoff & Location</Text>
          <Text style={styles.metaItem}>Original URL: {document.originalUrl}</Text>
          <Pressable
            accessibilityRole="link"
            accessibilityLabel={`Open ${document.title} original URL in external browser (opens external website)`}
            onPress={() => {
              void openPublicUrl(document.originalUrl);
            }}
            style={({ pressed }) => [
              styles.openButton,
              pressed && styles.openButtonPressed,
            ]}
          >
            <Text style={styles.openButtonText}>Open Public File ↗</Text>
          </Pressable>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionHeading}>Technical Metadata</Text>
          {document.filename ? (
            <Text style={styles.metaItem}>Filename: {document.filename}</Text>
          ) : null}
          {document.mimeType ? (
            <Text style={styles.metaItem}>MIME Type: {document.mimeType}</Text>
          ) : null}
          {typeof document.byteSize === "number" ? (
            <Text style={styles.metaItem}>Size: {document.byteSize} bytes</Text>
          ) : null}
          {document.publishedDate ? (
            <Text style={styles.metaItem}>Published Date: {document.publishedDate}</Text>
          ) : null}
          {document.archiveStatus ? (
            <Text style={styles.metaItem}>Archive Status: {document.archiveStatus}</Text>
          ) : null}
          {document.sha256 ? (
            <Text style={styles.metaItem}>SHA-256 Digest: {document.sha256}</Text>
          ) : null}
        </View>

        {document.sourceCopyText ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Document Text Preview</Text>
            <Text style={styles.fullSourceCopyText}>
              {document.sourceCopyText}
            </Text>
          </View>
        ) : null}

        {document.relatedEntityIds.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Related Entity IDs</Text>
            {document.relatedEntityIds.map((id) => (
              <Text key={id} style={styles.metaItem}>
                • {id}
              </Text>
            ))}
          </View>
        ) : null}

        {document.sourcePageUrls.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Source Page URLs</Text>
            {document.sourcePageUrls.map((url, idx) => (
              <Pressable
                key={`${url}-${idx}`}
                accessibilityRole="link"
                accessibilityLabel={`Open source page URL ${url} (opens external website)`}
                onPress={() => {
                  void openPublicUrl(url);
                }}
                style={({ pressed }) => [
                  styles.linkButton,
                  pressed && styles.linkButtonPressed,
                ]}
              >
                <Text style={styles.linkText}>• {url} ↗</Text>
              </Pressable>
            ))}
          </View>
        ) : null}

        {document.tags.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Tags</Text>
            <View style={styles.tagContainer}>
              {document.tags.map((tag) => (
                <Text key={tag} style={styles.tagBadge}>
                  #{tag}
                </Text>
              ))}
            </View>
          </View>
        ) : null}

        {document.audienceIds.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Audience</Text>
            <Text style={styles.metaItem}>
              {document.audienceIds.join(", ")}
            </Text>
          </View>
        ) : null}

        {document.sourceLinks.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Source Links</Text>
            {document.sourceLinks.map((link, idx) => (
              <Pressable
                key={`${link.url}-${idx}`}
                accessibilityRole="link"
                accessibilityLabel={`Open source link ${link.label || link.title || link.text || link.url} (opens external website)`}
                onPress={() => {
                  void openPublicUrl(link.url);
                }}
                style={({ pressed }) => [
                  styles.linkButton,
                  pressed && styles.linkButtonPressed,
                ]}
              >
                <Text style={styles.linkText}>Open source link ↗</Text>
                <Text style={styles.metaItem}>URL: {link.url}</Text>
                <Text style={styles.metaItem}>Kind: {link.kind}</Text>
                {link.label ? (
                  <Text style={styles.metaItem}>Label: {link.label}</Text>
                ) : null}
                {link.text ? (
                  <Text style={styles.metaItem}>Text: {link.text}</Text>
                ) : null}
                {link.title ? (
                  <Text style={styles.metaItem}>Title: {link.title}</Text>
                ) : null}
                {link.mimeType ? (
                  <Text style={styles.metaItem}>MIME Type: {link.mimeType}</Text>
                ) : null}
                {link.relatedEntityId ? (
                  <Text style={styles.metaItem}>
                    Related Entity ID: {link.relatedEntityId}
                  </Text>
                ) : null}
              </Pressable>
            ))}
          </View>
        ) : null}

        <View style={styles.provenanceBox}>
          <Text style={styles.provenanceText}>
            Source Provenance Records: {document.provenanceCount}
          </Text>
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: theme.spacing.md,
    marginBottom: theme.spacing.lg,
  },
  backButton: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.md,
    paddingVertical: theme.spacing.md,
    paddingHorizontal: theme.spacing.lg,
    minHeight: 48,
    alignSelf: "flex-start",
    justifyContent: "center",
  },
  backButtonPressed: {
    backgroundColor: theme.colors.border,
  },
  backButtonText: {
    ...theme.typography.caption,
    color: theme.colors.heading,
    fontWeight: "700",
  },
  card: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.xl,
    padding: theme.spacing.lg,
    gap: theme.spacing.md,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.colors.accent,
  },
  title: {
    ...theme.typography.title,
    color: theme.colors.heading,
  },
  section: {
    gap: theme.spacing.xs,
    marginTop: theme.spacing.xs,
  },
  sectionHeading: {
    ...theme.typography.cardTitle,
    fontSize: 16,
    color: theme.colors.heading,
  },
  summaryText: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
  },
  fullSourceCopyText: {
    ...theme.typography.body,
    color: theme.colors.text,
    lineHeight: 22,
  },
  metaItem: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
  },
  openButton: {
    backgroundColor: theme.colors.accent,
    borderRadius: theme.radii.md,
    paddingVertical: theme.spacing.md,
    paddingHorizontal: theme.spacing.lg,
    minHeight: 48,
    alignItems: "center",
    justifyContent: "center",
    marginTop: theme.spacing.xs,
    alignSelf: "flex-start",
  },
  openButtonPressed: {
    backgroundColor: theme.colors.accentHover,
  },
  openButtonText: {
    ...theme.typography.caption,
    color: theme.colors.accentContrast,
    fontWeight: "700",
  },
  tagContainer: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: theme.spacing.xs,
  },
  tagBadge: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    backgroundColor: theme.colors.statusNoticeBg,
    paddingHorizontal: theme.spacing.sm,
    paddingVertical: 2,
    borderRadius: theme.radii.sm,
  },
  linkButton: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.md,
    paddingVertical: theme.spacing.sm,
    paddingHorizontal: theme.spacing.md,
    minHeight: 44,
    justifyContent: "center",
    marginBottom: theme.spacing.xs,
  },
  linkButtonPressed: {
    backgroundColor: theme.colors.border,
  },
  linkText: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    fontWeight: "600",
  },
  provenanceBox: {
    borderTopColor: theme.colors.border,
    borderTopWidth: 1,
    paddingTop: theme.spacing.md,
    marginTop: theme.spacing.xs,
  },
  provenanceText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
});

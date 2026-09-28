import { Pressable, StyleSheet, Text, View } from "react-native";
import { openPublicUrl } from "../config/publicExternalLinks";
import { theme } from "../theme";
import type { NoticePresentationModel } from "./updatesModel";

interface NoticeDetailProps {
  readonly notice: NoticePresentationModel;
  readonly onBack: () => void;
}

export function NoticeDetail({ notice, onBack }: NoticeDetailProps) {
  return (
    <View style={styles.container}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Back to notices list"
        onPress={onBack}
        style={({ pressed }) => [
          styles.backButton,
          pressed && styles.backButtonPressed,
        ]}
      >
        <Text style={styles.backButtonText}>← Back to Notices</Text>
      </Pressable>

      <View style={styles.card}>
        <Text style={styles.eyebrow}>
          {notice.noticeNumber || "OFFICIAL NOTICE"}
        </Text>
        <Text accessibilityRole="header" style={styles.title}>
          {notice.title}
        </Text>

        {notice.sourceDateLabel ? (
          <Text style={styles.dateLabel}>Source Date: {notice.sourceDateLabel}</Text>
        ) : null}
        {notice.publishedAt ? (
          <Text style={styles.dateLabel}>Published At: {notice.publishedAt}</Text>
        ) : null}

        {notice.summary ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Summary</Text>
            <Text style={styles.summaryText}>{notice.summary}</Text>
          </View>
        ) : null}

        {notice.sourceCopyText ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Official Notice Content</Text>
            <Text style={styles.fullSourceCopyText}>
              {notice.sourceCopyText}
            </Text>
          </View>
        ) : null}

        {notice.relatedDepartments.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Departments</Text>
            {notice.relatedDepartments.map((dept) => (
              <Text key={dept.id} style={styles.metaItem}>
                • {dept.title ? `${dept.title} (${dept.id})` : dept.id}
              </Text>
            ))}
          </View>
        ) : null}

        {notice.relatedCampuses.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Campuses</Text>
            {notice.relatedCampuses.map((campus) => (
              <Text key={campus.id} style={styles.metaItem}>
                • {campus.title ? `${campus.title} (${campus.id})` : campus.id}
              </Text>
            ))}
          </View>
        ) : null}

        {notice.relatedPrograms.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Programmes</Text>
            {notice.relatedPrograms.map((prog) => (
              <Text key={prog.id} style={styles.metaItem}>
                • {prog.title ? `${prog.title} (${prog.id})` : prog.id}
              </Text>
            ))}
          </View>
        ) : null}

        {notice.relatedDocuments.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Related Public Documents</Text>
            {notice.relatedDocuments.map((doc) => (
              <View key={doc.id} style={styles.docRow}>
                <Text style={styles.docTitle}>
                  {doc.title ? `${doc.title} (${doc.id})` : doc.id}
                </Text>
                {doc.originalUrl ? (
                  <Pressable
                    accessibilityRole="link"
                    accessibilityLabel={`Open document ${doc.title || doc.id} (opens external website)`}
                    onPress={() => {
                      void openPublicUrl(doc.originalUrl);
                    }}
                    style={({ pressed }) => [
                      styles.docOpenButton,
                      pressed && styles.docOpenButtonPressed,
                    ]}
                  >
                    <Text style={styles.docOpenButtonText}>
                      Open Public Document ↗
                    </Text>
                  </Pressable>
                ) : null}
              </View>
            ))}
          </View>
        ) : null}

        {notice.tags.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Tags</Text>
            <View style={styles.tagContainer}>
              {notice.tags.map((tag) => (
                <Text key={tag} style={styles.tagBadge}>
                  #{tag}
                </Text>
              ))}
            </View>
          </View>
        ) : null}

        {notice.audienceIds.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Audience</Text>
            <Text style={styles.metaItem}>
              {notice.audienceIds.join(", ")}
            </Text>
          </View>
        ) : null}

        {notice.sourceLinks.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Source Links</Text>
            {notice.sourceLinks.map((link, idx) => (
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
            Source Provenance Records: {notice.provenanceCount}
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
  dateLabel: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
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
  docRow: {
    backgroundColor: theme.colors.surfaceMuted,
    padding: theme.spacing.md,
    borderRadius: theme.radii.md,
    gap: theme.spacing.xs,
  },
  docTitle: {
    ...theme.typography.body,
    fontWeight: "600",
    color: theme.colors.heading,
  },
  docOpenButton: {
    backgroundColor: theme.colors.accent,
    paddingVertical: theme.spacing.xs,
    paddingHorizontal: theme.spacing.md,
    borderRadius: theme.radii.sm,
    minHeight: 44,
    alignItems: "center",
    justifyContent: "center",
    alignSelf: "flex-start",
  },
  docOpenButtonPressed: {
    backgroundColor: theme.colors.accentHover,
  },
  docOpenButtonText: {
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

import { Pressable, StyleSheet, Text, View } from "react-native";
import { openPublicUrl } from "../config/publicExternalLinks";
import { theme } from "../theme";
import type { NewsPresentationModel } from "./updatesModel";

interface NewsDetailProps {
  readonly newsItem: NewsPresentationModel;
  readonly onBack: () => void;
}

export function NewsDetail({ newsItem, onBack }: NewsDetailProps) {
  return (
    <View style={styles.container}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Back to updates list"
        onPress={onBack}
        style={({ pressed }) => [
          styles.backButton,
          pressed && styles.backButtonPressed,
        ]}
      >
        <Text style={styles.backButtonText}>← Back to News & Events</Text>
      </Pressable>

      <View style={styles.card}>
        <Text style={styles.eyebrow}>NEWS ARTICLE</Text>
        <Text accessibilityRole="header" style={styles.title}>
          {newsItem.title}
        </Text>

        {newsItem.sourceDateLabel ? (
          <Text style={styles.dateLabel}>Source Date: {newsItem.sourceDateLabel}</Text>
        ) : null}
        {newsItem.publishedAt ? (
          <Text style={styles.dateLabel}>Published At: {newsItem.publishedAt}</Text>
        ) : null}

        {newsItem.summary ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Summary</Text>
            <Text style={styles.summaryText}>{newsItem.summary}</Text>
          </View>
        ) : null}

        {newsItem.sourceCopyText ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Article Content</Text>
            <Text style={styles.fullSourceCopyText}>
              {newsItem.sourceCopyText}
            </Text>
          </View>
        ) : null}

        {newsItem.relatedDepartments.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Departments</Text>
            {newsItem.relatedDepartments.map((dept) => (
              <Text key={dept.id} style={styles.metaItem}>
                • {dept.title ? `${dept.title} (${dept.id})` : dept.id}
              </Text>
            ))}
          </View>
        ) : null}

        {newsItem.relatedCampuses.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Campuses</Text>
            {newsItem.relatedCampuses.map((campus) => (
              <Text key={campus.id} style={styles.metaItem}>
                • {campus.title ? `${campus.title} (${campus.id})` : campus.id}
              </Text>
            ))}
          </View>
        ) : null}

        {newsItem.relatedPrograms.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Programmes</Text>
            {newsItem.relatedPrograms.map((prog) => (
              <Text key={prog.id} style={styles.metaItem}>
                • {prog.title ? `${prog.title} (${prog.id})` : prog.id}
              </Text>
            ))}
          </View>
        ) : null}

        {newsItem.relatedDocuments.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Related Documents</Text>
            {newsItem.relatedDocuments.map((doc) => (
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
                      Open Document ↗
                    </Text>
                  </Pressable>
                ) : null}
              </View>
            ))}
          </View>
        ) : null}

        {newsItem.tags.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Tags</Text>
            <View style={styles.tagContainer}>
              {newsItem.tags.map((tag) => (
                <Text key={tag} style={styles.tagBadge}>
                  #{tag}
                </Text>
              ))}
            </View>
          </View>
        ) : null}

        {newsItem.audienceIds.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Audience</Text>
            <Text style={styles.metaItem}>
              {newsItem.audienceIds.join(", ")}
            </Text>
          </View>
        ) : null}

        {newsItem.sourceLinks.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Source Links</Text>
            {newsItem.sourceLinks.map((link, idx) => (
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
            Source Provenance Records: {newsItem.provenanceCount}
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
    backgroundColor: "rgba(246,241,238,0.96)",
    borderColor: "rgba(132,119,120,0.30)",
    borderWidth: 1,
    borderRadius: theme.radii.md,
    paddingVertical: theme.spacing.md,
    paddingHorizontal: theme.spacing.lg,
    minHeight: 48,
    alignSelf: "flex-start",
    justifyContent: "center",
  },
  backButtonPressed: {
    backgroundColor: "rgba(132,119,120,0.30)",
  },
  backButtonText: {
    ...theme.typography.caption,
    color: "#2C2225",
    fontWeight: "700",
  },
  card: {
    backgroundColor: "rgba(255,253,250,0.96)",
    borderColor: "rgba(132,119,120,0.30)",
    borderWidth: 1,
    borderRadius: theme.radii.xl,
    padding: theme.spacing.lg,
    gap: theme.spacing.md,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: "#A3263B",
  },
  title: {
    ...theme.typography.title,
    color: "#2C2225",
  },
  dateLabel: {
    ...theme.typography.caption,
    color: "#766B70",
  },
  section: {
    gap: theme.spacing.xs,
    marginTop: theme.spacing.xs,
  },
  sectionHeading: {
    ...theme.typography.cardTitle,
    fontSize: 16,
    color: "#2C2225",
  },
  summaryText: {
    ...theme.typography.body,
    color: "#766B70",
  },
  fullSourceCopyText: {
    ...theme.typography.body,
    color: "#51474B",
    lineHeight: 22,
  },
  metaItem: {
    ...theme.typography.body,
    color: "#766B70",
  },
  docRow: {
    backgroundColor: "rgba(246,241,238,0.96)",
    padding: theme.spacing.md,
    borderRadius: theme.radii.md,
    gap: theme.spacing.xs,
  },
  docTitle: {
    ...theme.typography.body,
    fontWeight: "600",
    color: "#2C2225",
  },
  docOpenButton: {
    backgroundColor: "#A3263B",
    paddingVertical: theme.spacing.xs,
    paddingHorizontal: theme.spacing.md,
    borderRadius: theme.radii.sm,
    minHeight: 44,
    alignItems: "center",
    justifyContent: "center",
    alignSelf: "flex-start",
  },
  docOpenButtonPressed: {
    backgroundColor: "#B94B5D",
  },
  docOpenButtonText: {
    ...theme.typography.caption,
    color: "#FFFFFF",
    fontWeight: "700",
  },
  tagContainer: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: theme.spacing.xs,
  },
  tagBadge: {
    ...theme.typography.caption,
    color: "#A3263B",
    backgroundColor: "rgba(163,38,59,0.10)",
    paddingHorizontal: theme.spacing.sm,
    paddingVertical: 2,
    borderRadius: theme.radii.sm,
  },
  linkButton: {
    backgroundColor: "rgba(246,241,238,0.96)",
    borderColor: "rgba(132,119,120,0.30)",
    borderWidth: 1,
    borderRadius: theme.radii.md,
    paddingVertical: theme.spacing.sm,
    paddingHorizontal: theme.spacing.md,
    minHeight: 44,
    justifyContent: "center",
    marginBottom: theme.spacing.xs,
  },
  linkButtonPressed: {
    backgroundColor: "rgba(132,119,120,0.30)",
  },
  linkText: {
    ...theme.typography.caption,
    color: "#A3263B",
    fontWeight: "600",
  },
  provenanceBox: {
    borderTopColor: "rgba(132,119,120,0.30)",
    borderTopWidth: 1,
    paddingTop: theme.spacing.md,
    marginTop: theme.spacing.xs,
  },
  provenanceText: {
    ...theme.typography.caption,
    color: "#766B70",
  },
});

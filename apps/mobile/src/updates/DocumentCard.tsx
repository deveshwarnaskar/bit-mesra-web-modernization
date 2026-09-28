import { Pressable, StyleSheet, Text, View } from "react-native";
import { openPublicUrl } from "../config/publicExternalLinks";
import { theme } from "../theme";
import type { DocumentPresentationModel } from "./updatesModel";

interface DocumentCardProps {
  readonly document: DocumentPresentationModel;
  readonly onSelect: () => void;
}

export function DocumentCard({ document, onSelect }: DocumentCardProps) {
  return (
    <View style={styles.card}>
      <View style={styles.headerRow}>
        <Text style={styles.badge}>{document.mimeType || "Document"}</Text>
        {document.publishedDate ? (
          <Text style={styles.date}>{document.publishedDate}</Text>
        ) : null}
      </View>

      <Text accessibilityRole="header" style={styles.title}>
        {document.title}
      </Text>

      {document.summary ? (
        <Text style={styles.summary}>{document.summary}</Text>
      ) : null}

      {document.filename ? (
        <Text style={styles.filename}>File: {document.filename}</Text>
      ) : null}

      <View style={styles.actionsRow}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={`View document details for ${document.title}`}
          onPress={onSelect}
          style={({ pressed }) => [
            styles.detailButton,
            pressed && styles.detailButtonPressed,
          ]}
        >
          <Text style={styles.detailButtonText}>View Document Details</Text>
        </Pressable>

        {document.originalUrl ? (
          <Pressable
            accessibilityRole="link"
            accessibilityLabel={`Open ${document.title} in external browser (opens external website)`}
            onPress={() => {
              void openPublicUrl(document.originalUrl);
            }}
            style={({ pressed }) => [
              styles.openButton,
              pressed && styles.openButtonPressed,
            ]}
          >
            <Text style={styles.openButtonText}>Open File ↗</Text>
          </Pressable>
        ) : null}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.lg,
    gap: theme.spacing.sm,
    marginBottom: theme.spacing.md,
    minHeight: 48,
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  badge: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    fontWeight: "700",
    backgroundColor: theme.colors.statusNoticeBg,
    paddingHorizontal: theme.spacing.sm,
    paddingVertical: 2,
    borderRadius: theme.radii.sm,
  },
  date: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
  title: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
  },
  summary: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
  },
  filename: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
    fontStyle: "italic",
  },
  actionsRow: {
    flexDirection: "row",
    gap: theme.spacing.md,
    marginTop: theme.spacing.xs,
    flexWrap: "wrap",
  },
  detailButton: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.md,
    paddingVertical: theme.spacing.md,
    paddingHorizontal: theme.spacing.lg,
    minHeight: 48,
    alignItems: "center",
    justifyContent: "center",
    flexGrow: 1,
  },
  detailButtonPressed: {
    backgroundColor: theme.colors.border,
  },
  detailButtonText: {
    ...theme.typography.caption,
    color: theme.colors.heading,
    fontWeight: "600",
  },
  openButton: {
    backgroundColor: theme.colors.accent,
    borderRadius: theme.radii.md,
    paddingVertical: theme.spacing.md,
    paddingHorizontal: theme.spacing.lg,
    minHeight: 48,
    alignItems: "center",
    justifyContent: "center",
    flexGrow: 1,
  },
  openButtonPressed: {
    backgroundColor: theme.colors.accentHover,
  },
  openButtonText: {
    ...theme.typography.caption,
    color: theme.colors.accentContrast,
    fontWeight: "700",
  },
});

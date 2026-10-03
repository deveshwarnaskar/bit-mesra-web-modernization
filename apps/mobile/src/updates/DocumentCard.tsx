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
    backgroundColor: "rgba(21,16,47,0.92)",
    borderColor: "rgba(124,58,237,0.30)",
    borderWidth: 1,
    borderRadius: 18,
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
    color: "#FF3D8D",
    fontWeight: "700",
    backgroundColor: "rgba(255,61,141,0.14)",
    paddingHorizontal: theme.spacing.sm,
    paddingVertical: 2,
    borderRadius: theme.radii.sm,
  },
  date: {
    ...theme.typography.caption,
    color: "#B8AED0",
  },
  title: {
    ...theme.typography.cardTitle,
    color: "#F8F4FF",
  },
  summary: {
    ...theme.typography.body,
    color: "#B8AED0",
  },
  filename: {
    ...theme.typography.caption,
    color: "#B8AED0",
    fontStyle: "italic",
  },
  actionsRow: {
    flexDirection: "row",
    gap: theme.spacing.md,
    marginTop: theme.spacing.xs,
    flexWrap: "wrap",
  },
  detailButton: {
    backgroundColor: "rgba(255,61,141,0.14)",
    borderColor: "rgba(124,58,237,0.30)",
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
    backgroundColor: "rgba(124,58,237,0.30)",
  },
  detailButtonText: {
    ...theme.typography.caption,
    color: "#F8F4FF",
    fontWeight: "600",
  },
  openButton: {
    backgroundColor: "#FF3D8D",
    borderRadius: theme.radii.md,
    paddingVertical: theme.spacing.md,
    paddingHorizontal: theme.spacing.lg,
    minHeight: 48,
    alignItems: "center",
    justifyContent: "center",
    flexGrow: 1,
  },
  openButtonPressed: {
    backgroundColor: "#5E1826",
  },
  openButtonText: {
    ...theme.typography.caption,
    color: "#F8F4FF",
    fontWeight: "700",
  },
});

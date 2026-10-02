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
    backgroundColor: "rgba(255,253,250,0.96)",
    borderColor: "rgba(132,119,120,0.30)",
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
    color: "#A3263B",
    fontWeight: "700",
    backgroundColor: "rgba(163,38,59,0.10)",
    paddingHorizontal: theme.spacing.sm,
    paddingVertical: 2,
    borderRadius: theme.radii.sm,
  },
  date: {
    ...theme.typography.caption,
    color: "#675E62",
  },
  title: {
    ...theme.typography.cardTitle,
    color: "#2C2225",
  },
  summary: {
    ...theme.typography.body,
    color: "#675E62",
  },
  filename: {
    ...theme.typography.caption,
    color: "#675E62",
    fontStyle: "italic",
  },
  actionsRow: {
    flexDirection: "row",
    gap: theme.spacing.md,
    marginTop: theme.spacing.xs,
    flexWrap: "wrap",
  },
  detailButton: {
    backgroundColor: "rgba(163,38,59,0.10)",
    borderColor: "rgba(132,119,120,0.30)",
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
    backgroundColor: "rgba(132,119,120,0.30)",
  },
  detailButtonText: {
    ...theme.typography.caption,
    color: "#2C2225",
    fontWeight: "600",
  },
  openButton: {
    backgroundColor: "#A3263B",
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
    color: "#2C2225",
    fontWeight: "700",
  },
});

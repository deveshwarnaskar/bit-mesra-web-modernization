import { StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

interface TrustStripProps {
  readonly schemaVersion: number;
  readonly snapshotVersion: number;
  readonly generatedAt: string;
}

export function TrustStrip({
  schemaVersion,
  snapshotVersion,
  generatedAt,
}: TrustStripProps) {
  const formattedDate = generatedAt ? generatedAt.split("T")[0] : "2026-09-27";

  return (
    <View
      style={styles.container}
      accessible
      accessibilityLabel={
        "Public snapshot state: Schema version " +
        schemaVersion +
        ", Snapshot version " +
        snapshotVersion +
        ", Generated " +
        formattedDate +
        ". Source-backed public content only."
      }
    >
      <View style={styles.topRow}>
        <View style={styles.dot} />
        <Text style={styles.heading}>PUBLIC SNAPSHOT PROVENANCE</Text>
      </View>
      <Text style={styles.text}>
        Normalized snapshot · schema v{schemaVersion} · v{snapshotVersion} (
        {formattedDate})
      </Text>
      <Text style={styles.subtext}>
        Source-backed public BIT Mesra content. No private ERP, student-account,
        or staff-account data is bundled in the app.
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    backgroundColor: theme.home.panel,
    borderColor: theme.home.hairline,
    borderWidth: 1,
    borderRadius: theme.radii.xl,
    padding: theme.spacing.md,
    gap: 7,
  },
  topRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  dot: {
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: theme.home.success,
  },
  heading: {
    ...theme.typography.eyebrow,
    color: theme.home.textMuted,
    fontSize: 9,
  },
  text: {
    ...theme.typography.caption,
    fontWeight: "600",
    color: theme.home.text,
  },
  subtext: {
    ...theme.typography.caption,
    fontSize: 12,
    lineHeight: 17,
    color: theme.home.textMuted,
  },
});

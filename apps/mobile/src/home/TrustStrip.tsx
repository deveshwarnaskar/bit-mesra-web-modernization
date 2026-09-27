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
      accessibilityLabel={`Fixture snapshot state: Schema version ${schemaVersion}, Snapshot version ${snapshotVersion}, Generated ${formattedDate}. Synthetic test data; normalized data pipeline arrives at MOB-010.`}
    >
      <Text style={styles.heading}>FIXTURE SNAPSHOT PROVENANCE</Text>
      <Text style={styles.text}>
        Fixture snapshot • schema v{schemaVersion} • v{snapshotVersion} ({formattedDate})
      </Text>
      <Text style={styles.subtext}>
        Synthetic test data for Gate 4 mobile components. Normalized institutional snapshot pipeline connects at MOB-010.
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.md,
    padding: theme.spacing.md,
    gap: 4,
  },
  heading: {
    ...theme.typography.eyebrow,
    color: theme.colors.textMuted,
    fontSize: 10,
  },
  text: {
    ...theme.typography.caption,
    fontWeight: "600",
    color: theme.colors.text,
  },
  subtext: {
    ...theme.typography.caption,
    fontSize: 12,
    lineHeight: 16,
    color: theme.colors.textMuted,
  },
});

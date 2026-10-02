import { StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

export interface AcademicStatStripProps {
  readonly departmentCount: number;
  readonly programCount: number;
  readonly campusCount: number;
}

export function AcademicStatStrip({
  departmentCount,
  programCount,
  campusCount,
}: AcademicStatStripProps) {
  return (
    <View
      style={styles.container}
      accessible
      accessibilityLabel={`Catalog stats: ${departmentCount} departments, ${programCount} programmes, ${campusCount} campuses`}
    >
      <View style={styles.statCard}>
        <Text style={styles.statNumber}>{departmentCount}</Text>
        <Text style={styles.statLabel}>Departments</Text>
      </View>
      <View style={styles.statDivider} />
      <View style={styles.statCard}>
        <Text style={styles.statNumber}>{programCount}</Text>
        <Text style={styles.statLabel}>Programmes</Text>
      </View>
      <View style={styles.statDivider} />
      <View style={styles.statCard}>
        <Text style={styles.statNumber}>{campusCount}</Text>
        <Text style={styles.statLabel}>Campuses</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-around",
    backgroundColor: "#0C1723",
    borderColor: "rgba(110, 137, 159, 0.16)",
    borderWidth: 1,
    borderRadius: 18,
    paddingVertical: theme.spacing.md,
    paddingHorizontal: theme.spacing.sm,
  },
  statCard: {
    flex: 1,
    alignItems: "center",
    gap: 2,
  },
  statNumber: {
    ...theme.typography.subtitle,
    color: "#55DEFA",
    fontWeight: "700",
  },
  statLabel: {
    ...theme.typography.caption,
    color: "#8FA3B6",
    fontSize: 12,
  },
  statDivider: {
    width: 1,
    height: 28,
    backgroundColor: "rgba(110, 137, 159, 0.16)",
  },
});

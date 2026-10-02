import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import type { AcademicDepartmentCardModel } from "./academicsModel";

export interface DepartmentCardProps {
  readonly department: AcademicDepartmentCardModel;
  readonly onSelect: (department: AcademicDepartmentCardModel) => void;
}

export function DepartmentCard({ department, onSelect }: DepartmentCardProps) {
  const programCount = department.programIds.length;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`Department: ${department.title}${department.code ? `, code ${department.code}` : ""}. View details.`}
      style={({ pressed }) => [styles.card, pressed && styles.pressed]}
      onPress={() => onSelect(department)}
    >
      <View style={styles.headerRow}>
        <Text style={styles.title}>{department.title}</Text>
        {department.code && (
          <View style={styles.codeBadge}>
            <Text style={styles.codeText}>{department.code}</Text>
          </View>
        )}
      </View>

      {department.location && (
        <Text style={styles.locationText}>Location: {department.location}</Text>
      )}

      {department.summary && (
        <Text style={styles.summaryText} numberOfLines={2}>
          {department.summary}
        </Text>
      )}

      {department.sourceCopyText ? (
        <Text style={styles.previewText} numberOfLines={3}>
          {department.sourceCopyText}
        </Text>
      ) : null}

      <View style={styles.footerRow}>
        {programCount > 0 && (
          <Text style={styles.metaText}>{programCount} programmes</Text>
        )}
        <Text style={styles.actionText}>View details →</Text>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: "#0D1824",
    borderColor: "rgba(110, 137, 159, 0.18)",
    borderWidth: 1,
    borderRadius: 18,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
    minHeight: 64,
  },
  pressed: {
    opacity: 0.85,
    borderColor: "#55DEFA",
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: theme.spacing.sm,
  },
  title: {
    ...theme.typography.cardTitle,
    color: "#F4F7FA",
    flex: 1,
  },
  codeBadge: {
    backgroundColor: "rgba(80, 221, 251, 0.10)",
    borderRadius: theme.radii.sm,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  codeText: {
    ...theme.typography.caption,
    fontSize: 11,
    color: "#55DEFA",
    fontWeight: "700",
  },
  locationText: {
    ...theme.typography.caption,
    color: "#8FA3B6",
  },
  summaryText: {
    ...theme.typography.body,
    fontSize: 14,
    lineHeight: 20,
    color: "#C7D2DC",
  },
  previewText: {
    ...theme.typography.caption,
    color: "#8FA3B6",
    lineHeight: 18,
  },
  footerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: theme.spacing.xs,
  },
  metaText: {
    ...theme.typography.caption,
    color: "#8FA3B6",
    fontWeight: "500",
  },
  actionText: {
    ...theme.typography.caption,
    color: "#55DEFA",
    fontWeight: "600",
  },
});

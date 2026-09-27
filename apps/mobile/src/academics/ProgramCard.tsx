import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import type { AcademicProgramCardModel } from "./academicsModel";

export interface ProgramCardProps {
  readonly program: AcademicProgramCardModel;
  readonly onSelect: (program: AcademicProgramCardModel) => void;
}

export function ProgramCard({ program, onSelect }: ProgramCardProps) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`Programme: ${program.title}${program.programCode ? `, code ${program.programCode}` : ""}. View details.`}
      style={({ pressed }) => [styles.card, pressed && styles.pressed]}
      onPress={() => onSelect(program)}
    >
      <View style={styles.headerRow}>
        <Text style={styles.title}>{program.title}</Text>
        {program.degreeLevel && (
          <View style={styles.degreeBadge}>
            <Text style={styles.degreeText}>{program.degreeLevel.toUpperCase()}</Text>
          </View>
        )}
      </View>

      <View style={styles.metaRow}>
        {program.programCode && (
          <Text style={styles.metaBadgeText}>Code: {program.programCode}</Text>
        )}
        {program.duration && (
          <Text style={styles.metaBadgeText}>Duration: {program.duration}</Text>
        )}
        {typeof program.intake === "number" && (
          <Text style={styles.metaBadgeText}>Intake: {program.intake}</Text>
        )}
      </View>

      {program.summary && (
        <Text style={styles.summaryText} numberOfLines={2}>
          {program.summary}
        </Text>
      )}

      {program.sourceCopyText ? (
        <Text style={styles.previewText} numberOfLines={3}>
          {program.sourceCopyText}
        </Text>
      ) : null}

      <View style={styles.footerRow}>
        <Text style={styles.actionText}>View details →</Text>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
    minHeight: 64,
  },
  pressed: {
    opacity: 0.85,
    borderColor: theme.colors.borderStrong,
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: theme.spacing.sm,
  },
  title: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
    flex: 1,
  },
  degreeBadge: {
    backgroundColor: theme.colors.statusReadyBg,
    borderRadius: theme.radii.sm,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  degreeText: {
    ...theme.typography.caption,
    fontSize: 11,
    color: theme.colors.statusReadyText,
    fontWeight: "700",
  },
  metaRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: theme.spacing.sm,
  },
  metaBadgeText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
    fontSize: 12,
  },
  summaryText: {
    ...theme.typography.body,
    fontSize: 14,
    lineHeight: 20,
    color: theme.colors.text,
  },
  previewText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
    lineHeight: 18,
  },
  footerRow: {
    flexDirection: "row",
    justifyContent: "flex-end",
    alignItems: "center",
    marginTop: theme.spacing.xs,
  },
  actionText: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    fontWeight: "600",
  },
});

import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import type {
  AcademicProgramCardModel,
  ResolvedRelation,
} from "./academicsModel";

export interface ProgramDetailProps {
  readonly program: AcademicProgramCardModel;
  readonly relatedDepartments: readonly ResolvedRelation[];
  readonly onBack: () => void;
  readonly onSelectDepartment?: (departmentId: string) => void;
}

export function ProgramDetail({
  program,
  relatedDepartments,
  onBack,
  onSelectDepartment,
}: ProgramDetailProps) {
  return (
    <View style={styles.container}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Back to programmes"
        style={({ pressed }) => [styles.backButton, pressed && styles.pressed]}
        onPress={onBack}
      >
        <Text style={styles.backButtonText}>← Back to programmes</Text>
      </Pressable>

      <View style={styles.card}>
        <View style={styles.headerRow}>
          <Text style={styles.eyebrow}>PROGRAMME DETAIL</Text>
          {program.degreeLevel && (
            <View style={styles.degreeBadge}>
              <Text style={styles.degreeText}>
                {program.degreeLevel.toUpperCase()}
              </Text>
            </View>
          )}
        </View>

        <Text accessibilityRole="header" style={styles.title}>
          {program.title}
        </Text>

        {program.summary && (
          <View style={styles.summaryBox}>
            <Text style={styles.summaryLabel}>FIXTURE SUMMARY METADATA</Text>
            <Text style={styles.summaryBody}>{program.summary}</Text>
          </View>
        )}

        <View style={styles.metaSection}>
          <Text style={styles.sectionHeading}>Programme Information</Text>
          {program.programCode && (
            <Text style={styles.metaText}>
              <Text style={styles.metaLabel}>Programme Code: </Text>
              {program.programCode}
            </Text>
          )}
          {program.duration && (
            <Text style={styles.metaText}>
              <Text style={styles.metaLabel}>Duration: </Text>
              {program.duration}
            </Text>
          )}
          {typeof program.intake === "number" && (
            <Text style={styles.metaText}>
              <Text style={styles.metaLabel}>Intake: </Text>
              {program.intake} seats
            </Text>
          )}
        </View>

        <View style={styles.metaSection}>
          <Text style={styles.sectionHeading}>Relationship Counts</Text>
          <View style={styles.countGrid}>
            {program.departmentIds.length > 0 && (
              <Text style={styles.metaText}>
                Departments: {program.departmentIds.length}
              </Text>
            )}
            {program.campusIds.length > 0 && (
              <Text style={styles.metaText}>
                Campuses: {program.campusIds.length}
              </Text>
            )}
          </View>
        </View>

        {program.sourceCopyText ? (
          <View style={styles.copySection}>
            <Text style={styles.sectionHeading}>Source Copy Text</Text>
            <Text style={styles.fullSourceCopyText}>{program.sourceCopyText}</Text>
          </View>
        ) : null}

        {relatedDepartments.length > 0 && (
          <View style={styles.relatedSection}>
            <Text style={styles.sectionHeading}>Related departments</Text>
            {relatedDepartments.map((dept) => (
              <Pressable
                key={dept.id}
                accessibilityRole="button"
                accessibilityLabel={`Related department: ${dept.title}`}
                style={({ pressed }) => [
                  styles.relatedItem,
                  pressed && styles.pressed,
                ]}
                onPress={() => onSelectDepartment?.(dept.id)}
              >
                <Text style={styles.relatedItemText}>{dept.title}</Text>
                <Text style={styles.relatedItemArrow}>→</Text>
              </Pressable>
            ))}
          </View>
        )}

        <View style={styles.provenanceBox}>
          <Text style={styles.provenanceText}>
            Source Provenance: {program.provenanceCount} record(s) |{" "}
            {program.sourceLinksCount} source link(s)
          </Text>
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: theme.spacing.md,
  },
  backButton: {
    minHeight: 44,
    justifyContent: "center",
    alignItems: "flex-start",
    paddingVertical: theme.spacing.xs,
    paddingHorizontal: theme.spacing.xs,
  },
  backButtonText: {
    ...theme.typography.body,
    fontWeight: "600",
    color: theme.colors.accent,
  },
  pressed: {
    opacity: 0.85,
  },
  card: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.xl,
    padding: theme.spacing.lg,
    gap: theme.spacing.md,
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.colors.accent,
  },
  degreeBadge: {
    backgroundColor: theme.colors.statusReadyBg,
    borderRadius: theme.radii.sm,
    paddingHorizontal: 8,
    paddingVertical: 3,
  },
  degreeText: {
    ...theme.typography.caption,
    fontSize: 12,
    color: theme.colors.statusReadyText,
    fontWeight: "700",
  },
  title: {
    ...theme.typography.subtitle,
    color: theme.colors.heading,
  },
  summaryBox: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.md,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
  },
  summaryLabel: {
    ...theme.typography.caption,
    fontSize: 11,
    fontWeight: "700",
    color: theme.colors.textMuted,
    letterSpacing: 0.8,
  },
  summaryBody: {
    ...theme.typography.body,
    color: theme.colors.text,
  },
  metaSection: {
    gap: theme.spacing.xs,
  },
  sectionHeading: {
    ...theme.typography.cardTitle,
    fontSize: 15,
    color: theme.colors.heading,
  },
  metaText: {
    ...theme.typography.body,
    fontSize: 14,
    color: theme.colors.text,
  },
  metaLabel: {
    fontWeight: "600",
    color: theme.colors.heading,
  },
  countGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: theme.spacing.md,
  },
  copySection: {
    gap: theme.spacing.xs,
  },
  fullSourceCopyText: {
    ...theme.typography.body,
    color: theme.colors.text,
    lineHeight: 22,
  },
  relatedSection: {
    gap: theme.spacing.xs,
  },
  relatedItem: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.md,
    padding: theme.spacing.md,
    minHeight: 44,
  },
  relatedItemText: {
    ...theme.typography.body,
    fontWeight: "500",
    color: theme.colors.heading,
    flex: 1,
  },
  relatedItemArrow: {
    ...theme.typography.body,
    fontWeight: "700",
    color: theme.colors.accent,
  },
  provenanceBox: {
    borderTopColor: theme.colors.border,
    borderTopWidth: 1,
    paddingTop: theme.spacing.sm,
    marginTop: theme.spacing.xs,
  },
  provenanceText: {
    ...theme.typography.caption,
    fontSize: 12,
    color: theme.colors.textMuted,
  },
});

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
    color: "#A3263B",
  },
  pressed: {
    opacity: 0.85,
  },
  card: {
    backgroundColor: "rgba(255,253,250,0.96)",
    borderColor: "rgba(132,119,120,0.30)",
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
    color: "#A3263B",
  },
  degreeBadge: {
    backgroundColor: "rgba(163,38,59,0.10)",
    borderRadius: theme.radii.sm,
    paddingHorizontal: 8,
    paddingVertical: 3,
  },
  degreeText: {
    ...theme.typography.caption,
    fontSize: 12,
    color: "#A3263B",
    fontWeight: "700",
  },
  title: {
    ...theme.typography.subtitle,
    color: "#2C2225",
  },
  summaryBox: {
    backgroundColor: "rgba(246,241,238,0.96)",
    borderColor: "rgba(132,119,120,0.30)",
    borderWidth: 1,
    borderRadius: theme.radii.md,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
  },
  summaryLabel: {
    ...theme.typography.caption,
    fontSize: 11,
    fontWeight: "700",
    color: "#766B70",
    letterSpacing: 0.8,
  },
  summaryBody: {
    ...theme.typography.body,
    color: "#51474B",
  },
  metaSection: {
    gap: theme.spacing.xs,
  },
  sectionHeading: {
    ...theme.typography.cardTitle,
    fontSize: 15,
    color: "#2C2225",
  },
  metaText: {
    ...theme.typography.body,
    fontSize: 14,
    color: "#51474B",
  },
  metaLabel: {
    fontWeight: "600",
    color: "#2C2225",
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
    color: "#51474B",
    lineHeight: 22,
  },
  relatedSection: {
    gap: theme.spacing.xs,
  },
  relatedItem: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    backgroundColor: "rgba(246,241,238,0.96)",
    borderColor: "rgba(132,119,120,0.30)",
    borderWidth: 1,
    borderRadius: theme.radii.md,
    padding: theme.spacing.md,
    minHeight: 44,
  },
  relatedItemText: {
    ...theme.typography.body,
    fontWeight: "500",
    color: "#2C2225",
    flex: 1,
  },
  relatedItemArrow: {
    ...theme.typography.body,
    fontWeight: "700",
    color: "#A3263B",
  },
  provenanceBox: {
    borderTopColor: "rgba(132,119,120,0.30)",
    borderTopWidth: 1,
    paddingTop: theme.spacing.sm,
    marginTop: theme.spacing.xs,
  },
  provenanceText: {
    ...theme.typography.caption,
    fontSize: 12,
    color: "#766B70",
  },
});

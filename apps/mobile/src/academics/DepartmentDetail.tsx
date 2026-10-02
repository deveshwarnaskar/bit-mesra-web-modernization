import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import type {
  AcademicDepartmentCardModel,
  ResolvedRelation,
} from "./academicsModel";

export interface DepartmentDetailProps {
  readonly department: AcademicDepartmentCardModel;
  readonly relatedPrograms: readonly ResolvedRelation[];
  readonly onBack: () => void;
  readonly onSelectProgram?: (programId: string) => void;
}

export function DepartmentDetail({
  department,
  relatedPrograms,
  onBack,
  onSelectProgram,
}: DepartmentDetailProps) {
  return (
    <View style={styles.container}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Back to departments"
        style={({ pressed }) => [styles.backButton, pressed && styles.pressed]}
        onPress={onBack}
      >
        <Text style={styles.backButtonText}>← Back to departments</Text>
      </Pressable>

      <View style={styles.card}>
        <View style={styles.headerRow}>
          <Text style={styles.eyebrow}>DEPARTMENT DETAIL</Text>
          {department.code && (
            <View style={styles.codeBadge}>
              <Text style={styles.codeText}>{department.code}</Text>
            </View>
          )}
        </View>

        <Text accessibilityRole="header" style={styles.title}>
          {department.title}
        </Text>

        {department.summary && (
          <View style={styles.summaryBox}>
            <Text style={styles.summaryLabel}>FIXTURE SUMMARY METADATA</Text>
            <Text style={styles.summaryBody}>{department.summary}</Text>
          </View>
        )}

        {(department.contactEmail ||
          department.contactPhone ||
          department.location) && (
          <View style={styles.metaSection}>
            <Text style={styles.sectionHeading}>Contact & Location</Text>
            {department.location && (
              <Text style={styles.metaText}>
                <Text style={styles.metaLabel}>Location: </Text>
                {department.location}
              </Text>
            )}
            {department.contactEmail && (
              <Text style={styles.metaText}>
                <Text style={styles.metaLabel}>Email: </Text>
                {department.contactEmail}
              </Text>
            )}
            {department.contactPhone && (
              <Text style={styles.metaText}>
                <Text style={styles.metaLabel}>Phone: </Text>
                {department.contactPhone}
              </Text>
            )}
          </View>
        )}

        <View style={styles.metaSection}>
          <Text style={styles.sectionHeading}>Content & Relationship Counts</Text>
          <View style={styles.countGrid}>
            {department.programIds.length > 0 && (
              <Text style={styles.metaText}>
                Programmes: {department.programIds.length}
              </Text>
            )}
            {department.personIds.length > 0 && (
              <Text style={styles.metaText}>
                Faculty/Staff: {department.personIds.length}
              </Text>
            )}
            {department.noticeIds.length > 0 && (
              <Text style={styles.metaText}>
                Notices: {department.noticeIds.length}
              </Text>
            )}
            {department.campusIds.length > 0 && (
              <Text style={styles.metaText}>
                Campuses: {department.campusIds.length}
              </Text>
            )}
          </View>
        </View>

        {department.sourceCopyText ? (
          <View style={styles.copySection}>
            <Text style={styles.sectionHeading}>Source Copy Text</Text>
            <Text style={styles.fullSourceCopyText}>
              {department.sourceCopyText}
            </Text>
          </View>
        ) : null}

        {relatedPrograms.length > 0 && (
          <View style={styles.relatedSection}>
            <Text style={styles.sectionHeading}>Related programmes</Text>
            {relatedPrograms.map((prog) => (
              <Pressable
                key={prog.id}
                accessibilityRole="button"
                accessibilityLabel={`Related programme: ${prog.title}`}
                style={({ pressed }) => [
                  styles.relatedItem,
                  pressed && styles.pressed,
                ]}
                onPress={() => onSelectProgram?.(prog.id)}
              >
                <Text style={styles.relatedItemText}>{prog.title}</Text>
                <Text style={styles.relatedItemArrow}>→</Text>
              </Pressable>
            ))}
          </View>
        )}

        <View style={styles.provenanceBox}>
          <Text style={styles.provenanceText}>
            Source Provenance: {department.provenanceCount} record(s) |{" "}
            {department.sourceLinksCount} source link(s)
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
    color: "#79E9FF",
  },
  pressed: {
    opacity: 0.85,
  },
  card: {
    backgroundColor: "rgba(14, 21, 53, 0.88)",
    borderColor: "rgba(131, 226, 255, 0.31)",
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
    color: "#79E9FF",
  },
  codeBadge: {
    backgroundColor: "rgba(103, 221, 255, 0.18)",
    borderRadius: theme.radii.sm,
    paddingHorizontal: 8,
    paddingVertical: 3,
  },
  codeText: {
    ...theme.typography.caption,
    fontSize: 12,
    color: "#79E9FF",
    fontWeight: "700",
  },
  title: {
    ...theme.typography.subtitle,
    color: "#FFFFFF",
  },
  summaryBox: {
    backgroundColor: "rgba(36, 49, 87, 0.85)",
    borderColor: "rgba(131, 226, 255, 0.31)",
    borderWidth: 1,
    borderRadius: theme.radii.md,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
  },
  summaryLabel: {
    ...theme.typography.caption,
    fontSize: 11,
    fontWeight: "700",
    color: "#AEBBD9",
    letterSpacing: 0.8,
  },
  summaryBody: {
    ...theme.typography.body,
    color: "#DCE5F7",
  },
  metaSection: {
    gap: theme.spacing.xs,
  },
  sectionHeading: {
    ...theme.typography.cardTitle,
    fontSize: 15,
    color: "#FFFFFF",
  },
  metaText: {
    ...theme.typography.body,
    fontSize: 14,
    color: "#DCE5F7",
  },
  metaLabel: {
    fontWeight: "600",
    color: "#FFFFFF",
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
    color: "#DCE5F7",
    lineHeight: 22,
  },
  relatedSection: {
    gap: theme.spacing.xs,
  },
  relatedItem: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    backgroundColor: "rgba(36, 49, 87, 0.85)",
    borderColor: "rgba(131, 226, 255, 0.31)",
    borderWidth: 1,
    borderRadius: theme.radii.md,
    padding: theme.spacing.md,
    minHeight: 44,
  },
  relatedItemText: {
    ...theme.typography.body,
    fontWeight: "500",
    color: "#FFFFFF",
    flex: 1,
  },
  relatedItemArrow: {
    ...theme.typography.body,
    fontWeight: "700",
    color: "#79E9FF",
  },
  provenanceBox: {
    borderTopColor: "rgba(131, 226, 255, 0.31)",
    borderTopWidth: 1,
    paddingTop: theme.spacing.sm,
    marginTop: theme.spacing.xs,
  },
  provenanceText: {
    ...theme.typography.caption,
    fontSize: 12,
    color: "#AEBBD9",
  },
});

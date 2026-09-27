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
  codeBadge: {
    backgroundColor: theme.colors.statusNoticeBg,
    borderRadius: theme.radii.sm,
    paddingHorizontal: 8,
    paddingVertical: 3,
  },
  codeText: {
    ...theme.typography.caption,
    fontSize: 12,
    color: theme.colors.statusNoticeText,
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

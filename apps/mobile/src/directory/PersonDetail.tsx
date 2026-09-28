import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import type { DirectoryPersonCardModel, ResolvedRelation } from "./directoryModel";
import { getInitials } from "./PersonCard";

export interface PersonDetailProps {
  readonly person: DirectoryPersonCardModel;
  readonly resolvedDepartments?: readonly ResolvedRelation[];
  readonly resolvedCampuses?: readonly ResolvedRelation[];
  readonly onBack: () => void;
}

export function PersonDetail({
  person,
  resolvedDepartments = [],
  resolvedCampuses = [],
  onBack,
}: PersonDetailProps) {
  return (
    <View style={styles.container}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Back to directory"
        style={({ pressed }) => [styles.backButton, pressed && styles.pressed]}
        onPress={onBack}
      >
        <Text style={styles.backButtonText}>← Back to Directory</Text>
      </Pressable>

      <View style={styles.profileHeaderCard}>
        <View style={styles.avatarCircle}>
          <Text style={styles.avatarText}>{getInitials(person.title)}</Text>
        </View>

        <View style={styles.headerInfo}>
          <Text accessibilityRole="header" style={styles.title}>
            {person.title}
          </Text>

          {person.designation ? (
            <Text style={styles.designationText}>{person.designation}</Text>
          ) : null}

          {person.role ? (
            <Text style={styles.roleText}>{person.role}</Text>
          ) : null}
        </View>
      </View>

      {person.summary ? (
        <View style={styles.sectionCard}>
          <Text style={styles.sectionTitle}>Summary</Text>
          <Text style={styles.bodyText}>{person.summary}</Text>
        </View>
      ) : null}

      <View style={styles.sectionCard}>
        <Text style={styles.sectionTitle}>Institutional Details</Text>
        <View style={styles.detailsList}>
          {person.qualifications ? (
            <View style={styles.detailRow}>
              <Text style={styles.detailLabel}>Qualifications:</Text>
              <Text style={styles.detailValue}>{person.qualifications}</Text>
            </View>
          ) : null}

          {person.joinedDate ? (
            <View style={styles.detailRow}>
              <Text style={styles.detailLabel}>Joined Date:</Text>
              <Text style={styles.detailValue}>{person.joinedDate}</Text>
            </View>
          ) : null}

          {person.workExperience ? (
            <View style={styles.detailRow}>
              <Text style={styles.detailLabel}>Experience:</Text>
              <Text style={styles.detailValue}>{person.workExperience}</Text>
            </View>
          ) : null}

          {person.officeAddress ? (
            <View style={styles.detailRow}>
              <Text style={styles.detailLabel}>Office Address:</Text>
              <Text style={styles.detailValue}>{person.officeAddress}</Text>
            </View>
          ) : null}

          {resolvedDepartments.length > 0 ? (
            <View style={styles.detailRow}>
              <Text style={styles.detailLabel}>Departments:</Text>
              <Text style={styles.detailValue}>
                {resolvedDepartments.map((d) => d.title).join(", ")}
              </Text>
            </View>
          ) : null}

          {resolvedCampuses.length > 0 ? (
            <View style={styles.detailRow}>
              <Text style={styles.detailLabel}>Campuses:</Text>
              <Text style={styles.detailValue}>
                {resolvedCampuses.map((c) => c.title).join(", ")}
              </Text>
            </View>
          ) : null}
        </View>
      </View>

      {person.emailAddresses.length > 0 || person.phoneNumbers.length > 0 ? (
        <View style={styles.sectionCard}>
          <Text style={styles.sectionTitle}>Public Contact</Text>
          <View style={styles.detailsList}>
            {person.emailAddresses.map((email, idx) => (
              <View key={`email-${idx}`} style={styles.detailRow}>
                <Text style={styles.detailLabel}>Email:</Text>
                <Text style={styles.detailValue}>{email}</Text>
              </View>
            ))}
            {person.phoneNumbers.map((phone, idx) => (
              <View key={`phone-${idx}`} style={styles.detailRow}>
                <Text style={styles.detailLabel}>Phone:</Text>
                <Text style={styles.detailValue}>{phone}</Text>
              </View>
            ))}
          </View>
        </View>
      ) : null}

      {person.researchAreas.length > 0 ? (
        <View style={styles.sectionCard}>
          <Text style={styles.sectionTitle}>Research Areas</Text>
          <View style={styles.tagContainer}>
            {person.researchAreas.map((area, idx) => (
              <View key={`research-${idx}`} style={styles.tagPill}>
                <Text style={styles.tagText}>{area}</Text>
              </View>
            ))}
          </View>
        </View>
      ) : null}

      {person.sourceCopyText ? (
        <View style={styles.sectionCard}>
          <Text style={styles.sectionTitle}>Source Record Copy</Text>
          <Text style={styles.bodyText}>{person.sourceCopyText}</Text>
        </View>
      ) : null}

      <View style={styles.provenanceFooter}>
        <Text style={styles.provenanceText}>
          Provenance Sources: {person.provenanceCount} | Source Links: {person.sourceLinksCount}
        </Text>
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
    alignItems: "center",
    borderRadius: theme.radii.md,
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    paddingHorizontal: theme.spacing.md,
    paddingVertical: theme.spacing.sm,
    alignSelf: "flex-start",
  },
  backButtonText: {
    ...theme.typography.body,
    fontWeight: "600",
    color: theme.colors.accent,
  },
  pressed: {
    opacity: 0.85,
  },
  profileHeaderCard: {
    flexDirection: "row",
    alignItems: "center",
    gap: theme.spacing.md,
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
  },
  avatarCircle: {
    width: 64,
    height: 64,
    borderRadius: theme.radii.pill,
    backgroundColor: theme.colors.statusNoticeBg,
    borderColor: theme.colors.border,
    borderWidth: 1,
    alignItems: "center",
    justifyContent: "center",
  },
  avatarText: {
    ...theme.typography.subtitle,
    color: theme.colors.statusNoticeText,
    fontWeight: "700",
  },
  headerInfo: {
    flex: 1,
    gap: 2,
  },
  title: {
    ...theme.typography.subtitle,
    color: theme.colors.heading,
  },
  designationText: {
    ...theme.typography.body,
    fontWeight: "600",
    color: theme.colors.accent,
  },
  roleText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
  sectionCard: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.sm,
  },
  sectionTitle: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
  },
  bodyText: {
    ...theme.typography.body,
    color: theme.colors.text,
    lineHeight: 22,
  },
  detailsList: {
    gap: theme.spacing.xs,
  },
  detailRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: theme.spacing.xs,
  },
  detailLabel: {
    ...theme.typography.body,
    fontWeight: "600",
    color: theme.colors.heading,
  },
  detailValue: {
    ...theme.typography.body,
    color: theme.colors.text,
    flexShrink: 1,
  },
  tagContainer: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: theme.spacing.xs,
  },
  tagPill: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.pill,
    paddingHorizontal: theme.spacing.sm,
    paddingVertical: 4,
  },
  tagText: {
    ...theme.typography.caption,
    color: theme.colors.text,
    fontWeight: "500",
  },
  provenanceFooter: {
    padding: theme.spacing.sm,
    alignItems: "center",
  },
  provenanceText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
});

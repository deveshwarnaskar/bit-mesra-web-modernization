import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import { openPublicUrl } from "../config/publicExternalLinks";
import { PublicContactPanel } from "./PublicContactPanel";
import type { CampusPresentationModel } from "./publicInformationModel";

export interface CampusDetailProps {
  readonly campus: CampusPresentationModel;
  readonly onBack: () => void;
}

export function CampusDetail({ campus, onBack }: CampusDetailProps) {
  const hasSourceLinks = campus.sourceLinks && campus.sourceLinks.length > 0;
  const deptCount = campus.departmentIds ? campus.departmentIds.length : 0;
  const progCount = campus.programIds ? campus.programIds.length : 0;
  const noticeCount = campus.noticeIds ? campus.noticeIds.length : 0;

  return (
    <View style={styles.container}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Back to all campuses"
        style={styles.backButton}
        onPress={onBack}
      >
        <Text style={styles.backButtonText}>← Back to All Campuses</Text>
      </Pressable>

      <View style={styles.header}>
        <View style={styles.titleRow}>
          <Text accessibilityRole="header" style={styles.title}>
            {campus.title}
          </Text>
          {campus.code ? (
            <View style={styles.codeBadge}>
              <Text style={styles.codeText}>{campus.code}</Text>
            </View>
          ) : null}
        </View>

        {campus.establishedYear ? (
          <Text style={styles.establishedText}>Established: {campus.establishedYear}</Text>
        ) : null}

        {campus.summary ? <Text style={styles.summaryText}>{campus.summary}</Text> : null}
      </View>

      <View style={styles.copySection}>
        <Text style={styles.sectionHeading}>About Campus</Text>
        <Text style={styles.sourceCopyText}>{campus.sourceCopyText}</Text>
      </View>

      <PublicContactPanel
        heading="Campus Contacts & Channels"
        locationLabel={campus.locationLabel}
        address={campus.address}
        city={campus.city}
        state={campus.state}
        pincode={campus.pincode}
        contactEmail={campus.contactEmail}
        contactPhone={campus.contactPhone}
        websiteUrl={campus.websiteUrl}
      />

      <View style={styles.statsCard}>
        <Text style={styles.sectionHeading}>Campus Affiliations</Text>
        <View style={styles.statGrid}>
          <View style={styles.statBox}>
            <Text style={styles.statValue}>{deptCount}</Text>
            <Text style={styles.statLabel}>Departments</Text>
          </View>
          <View style={styles.statBox}>
            <Text style={styles.statValue}>{progCount}</Text>
            <Text style={styles.statLabel}>Programs</Text>
          </View>
          <View style={styles.statBox}>
            <Text style={styles.statValue}>{noticeCount}</Text>
            <Text style={styles.statLabel}>Notices</Text>
          </View>
        </View>
      </View>

      {hasSourceLinks ? (
        <View style={styles.linksCard}>
          <Text style={styles.sectionHeading}>Campus Source Links</Text>
          <View style={styles.linksList}>
            {campus.sourceLinks.map((link, idx) => (
              <Pressable
                key={`${link.url}-${idx}`}
                accessibilityRole="link"
                accessibilityLabel={`Open campus source link: ${link.label || link.text || link.url}`}
                onPress={() => void openPublicUrl(link.url)}
              >
                <Text style={styles.linkText}>
                  {link.label || link.text || link.title || link.url} ↗
                </Text>
              </Pressable>
            ))}
          </View>
        </View>
      ) : null}

      <View style={styles.provenanceRow}>
        <Text style={styles.provenanceText}>
          Verified campus records: {campus.provenanceCount} source disclosures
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
    paddingVertical: theme.spacing.xs,
    alignSelf: "flex-start",
  },
  backButtonText: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    fontWeight: "700",
  },
  header: {
    gap: theme.spacing.xs,
  },
  titleRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: theme.spacing.sm,
  },
  title: {
    ...theme.typography.title,
    color: theme.colors.heading,
    flex: 1,
  },
  codeBadge: {
    backgroundColor: theme.colors.statusNoticeBg,
    borderRadius: theme.radii.sm,
    paddingHorizontal: 8,
    paddingVertical: 4,
  },
  codeText: {
    ...theme.typography.caption,
    fontSize: 12,
    color: theme.colors.statusNoticeText,
    fontWeight: "700",
  },
  establishedText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
    fontWeight: "500",
  },
  summaryText: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
    lineHeight: 22,
  },
  copySection: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.sm,
  },
  sectionHeading: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
  },
  sourceCopyText: {
    ...theme.typography.body,
    color: theme.colors.text,
    lineHeight: 24,
  },
  statsCard: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.sm,
  },
  statGrid: {
    flexDirection: "row",
    justifyContent: "space-around",
    paddingTop: theme.spacing.xs,
  },
  statBox: {
    alignItems: "center",
  },
  statValue: {
    ...theme.typography.title,
    color: theme.colors.accent,
    fontSize: 22,
  },
  statLabel: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
  linksCard: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.sm,
  },
  linksList: {
    gap: theme.spacing.sm,
  },
  linkText: {
    ...theme.typography.body,
    fontSize: 14,
    color: theme.colors.accent,
    fontWeight: "600",
    textDecorationLine: "underline",
  },
  provenanceRow: {
    paddingVertical: theme.spacing.sm,
    borderTopWidth: 1,
    borderTopColor: theme.colors.border,
  },
  provenanceText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
    fontStyle: "italic",
  },
});

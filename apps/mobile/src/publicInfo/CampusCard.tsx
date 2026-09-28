import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import type { CampusPresentationModel } from "./publicInformationModel";

export interface CampusCardProps {
  readonly campus: CampusPresentationModel;
  readonly onSelect: (campus: CampusPresentationModel) => void;
}

export function CampusCard({ campus, onSelect }: CampusCardProps) {
  const locationSummary = [campus.locationLabel, campus.city, campus.state]
    .filter(Boolean)
    .join(", ");

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`Campus: ${campus.title}. Location: ${locationSummary || "Not specified"}. View campus details and public contacts.`}
      style={({ pressed }) => [styles.card, pressed && styles.pressed]}
      onPress={() => onSelect(campus)}
    >
      <View style={styles.headerRow}>
        <Text style={styles.title}>{campus.title}</Text>
        {campus.code ? (
          <View style={styles.codeBadge}>
            <Text style={styles.codeText}>{campus.code}</Text>
          </View>
        ) : null}
      </View>

      {locationSummary.length > 0 ? (
        <Text style={styles.locationText}>📍 {locationSummary}</Text>
      ) : null}

      {campus.summary ? (
        <Text style={styles.summaryText}>{campus.summary}</Text>
      ) : null}

      <View style={styles.footerRow}>
        {campus.establishedYear ? (
          <Text style={styles.metaText}>Est. {campus.establishedYear}</Text>
        ) : (
          <View />
        )}
        <Text style={styles.actionText}>View campus & contacts →</Text>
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
  codeBadge: {
    backgroundColor: theme.colors.statusNoticeBg,
    borderRadius: theme.radii.sm,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  codeText: {
    ...theme.typography.caption,
    fontSize: 11,
    color: theme.colors.statusNoticeText,
    fontWeight: "700",
  },
  locationText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
    fontWeight: "500",
  },
  summaryText: {
    ...theme.typography.body,
    fontSize: 14,
    lineHeight: 20,
    color: theme.colors.text,
  },
  footerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: theme.spacing.xs,
  },
  metaText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
  actionText: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    fontWeight: "600",
  },
});

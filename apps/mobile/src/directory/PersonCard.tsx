import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import type { DirectoryPersonCardModel, ResolvedRelation } from "./directoryModel";

export interface PersonCardProps {
  readonly person: DirectoryPersonCardModel;
  readonly resolvedDepartments?: readonly ResolvedRelation[];
  readonly resolvedCampuses?: readonly ResolvedRelation[];
  readonly onSelect: (person: DirectoryPersonCardModel) => void;
}

export function getInitials(name: string): string {
  if (!name) return "P";
  const clean = name.replace(/^(Dr\.|Prof\.|Mr\.|Mrs\.|Ms\.|Shri|Smt\.)\s+/i, "").trim();
  const parts = clean.split(/\s+/).filter(Boolean);
  if (parts.length === 0) return name.charAt(0).toUpperCase();
  if (parts.length === 1) return parts[0].charAt(0).toUpperCase();
  return (parts[0].charAt(0) + parts[parts.length - 1].charAt(0)).toUpperCase();
}

export function PersonCard({
  person,
  resolvedDepartments = [],
  resolvedCampuses = [],
  onSelect,
}: PersonCardProps) {
  const primaryRole = [person.designation, person.role].filter(Boolean).join(" • ");
  const primaryEmail = person.emailAddresses[0];
  const primaryPhone = person.phoneNumbers[0];

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`View profile for ${person.title}`}
      style={({ pressed }) => [styles.card, pressed && styles.pressed]}
      onPress={() => onSelect(person)}
    >
      <View style={styles.contentRow}>
        <View style={styles.avatarCircle}>
          <Text style={styles.avatarText}>{getInitials(person.title)}</Text>
        </View>

        <View style={styles.infoContainer}>
          <Text style={styles.title}>{person.title}</Text>

          {primaryRole ? (
            <Text style={styles.roleText}>{primaryRole}</Text>
          ) : null}

          {resolvedDepartments.length > 0 ? (
            <Text style={styles.metaText}>
              Dept: {resolvedDepartments.map((d) => d.title).join(", ")}
            </Text>
          ) : null}

          {resolvedCampuses.length > 0 ? (
            <Text style={styles.metaText}>
              Campus: {resolvedCampuses.map((c) => c.title).join(", ")}
            </Text>
          ) : null}

          {primaryEmail ? (
            <Text style={styles.contactText}>✉ {primaryEmail}</Text>
          ) : null}

          {primaryPhone ? (
            <Text style={styles.contactText}>📞 {primaryPhone}</Text>
          ) : null}
        </View>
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
    minHeight: 44,
  },
  pressed: {
    opacity: 0.85,
    backgroundColor: theme.colors.surfaceMuted,
  },
  contentRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: theme.spacing.md,
  },
  avatarCircle: {
    width: 48,
    height: 48,
    borderRadius: theme.radii.pill,
    backgroundColor: theme.colors.statusNoticeBg,
    borderColor: theme.colors.border,
    borderWidth: 1,
    alignItems: "center",
    justifyContent: "center",
  },
  avatarText: {
    ...theme.typography.cardTitle,
    color: theme.colors.statusNoticeText,
    fontWeight: "700",
  },
  infoContainer: {
    flex: 1,
    gap: theme.spacing.xs,
  },
  title: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
  },
  roleText: {
    ...theme.typography.body,
    fontSize: 14,
    fontWeight: "600",
    color: theme.colors.accent,
  },
  metaText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
  contactText: {
    ...theme.typography.caption,
    color: theme.colors.text,
  },
});

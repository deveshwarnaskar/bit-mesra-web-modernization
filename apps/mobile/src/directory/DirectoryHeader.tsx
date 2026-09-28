import { StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

export interface DirectoryHeaderProps {
  readonly title?: string;
  readonly eyebrow?: string;
  readonly description?: string;
}

export function DirectoryHeader({
  title = "Public Directory",
  eyebrow = "Institutional Directory",
  description = "Public institutional directory and faculty communication registry.",
}: DirectoryHeaderProps) {
  return (
    <View style={styles.container}>
      <View
        style={styles.disclosureBox}
        accessible
        accessibilityLabel="Directory prototype disclosure banner"
      >
        <Text style={styles.disclosureTitle}>
          FIXTURE-DRIVEN PUBLIC DIRECTORY PROTOTYPE
        </Text>
        <Text style={styles.disclosureText}>
          This screen presents synthetic fixture data for public institutional directory and faculty profiles.
          Real normalized snapshot integration will replace synthetic fixtures in MOB-010.
          Public-only information; no private staff or student account access.
        </Text>
      </View>

      <View style={styles.headerBox}>
        {eyebrow && <Text style={styles.eyebrow}>{eyebrow.toUpperCase()}</Text>}
        <Text accessibilityRole="header" style={styles.title}>
          {title}
        </Text>
        {description && <Text style={styles.description}>{description}</Text>}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: theme.spacing.md,
  },
  disclosureBox: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.md,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
  },
  disclosureTitle: {
    ...theme.typography.caption,
    fontWeight: "700",
    color: theme.colors.heading,
    letterSpacing: 0.8,
  },
  disclosureText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
    lineHeight: 18,
  },
  headerBox: {
    gap: theme.spacing.xs,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.colors.accent,
  },
  title: {
    ...theme.typography.title,
    color: theme.colors.heading,
  },
  description: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
  },
});

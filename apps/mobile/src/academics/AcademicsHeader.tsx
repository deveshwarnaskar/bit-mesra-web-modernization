import { StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

export interface AcademicsHeaderProps {
  readonly title?: string;
  readonly eyebrow?: string;
  readonly description?: string;
}

export function AcademicsHeader({
  title = "Study at BIT",
  eyebrow = "Departments",
  description = "Browse departments, programmes and source-backed academic information.",
}: AcademicsHeaderProps) {
  return (
    <View style={styles.container}>
      <View style={styles.headerBox}>
        {eyebrow && <Text style={styles.eyebrow}>{eyebrow.toUpperCase()}</Text>}
        <Text accessibilityRole="header" style={styles.title}>
          {title}
        </Text>
        {description && <Text style={styles.description}>{description}</Text>}
      </View>
      <View
        style={styles.disclosureBox}
        accessible
        accessibilityLabel="Prototype disclosure banner"
      >
        <Text style={styles.disclosureTitle}>
          SOURCE-BACKED PUBLIC ACADEMICS PROTOTYPE
        </Text>
        <Text style={styles.disclosureText}>
          This screen reads the reviewed normalized public snapshot. It contains
          public academic information only and does not connect to protected
          student or staff systems.
        </Text>
      </View>

    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: theme.spacing.md,
  },
  disclosureBox: {
    backgroundColor: "rgba(255,253,250,0.94)",
    borderColor: "rgba(132,119,120,0.30)",
    borderWidth: 1,
    borderRadius: theme.radii.md,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
  },
  disclosureTitle: {
    ...theme.typography.caption,
    fontWeight: "700",
    color: "#2C2225",
    letterSpacing: 0.8,
  },
  disclosureText: {
    ...theme.typography.caption,
    color: "#675E62",
    lineHeight: 18,
  },
  headerBox: {
    gap: theme.spacing.xs,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: "#A3263B",
  },
  title: {
    ...theme.typography.title,
    color: "#2C2225",
  },
  description: {
    ...theme.typography.body,
    color: "#675E62",
  },
});

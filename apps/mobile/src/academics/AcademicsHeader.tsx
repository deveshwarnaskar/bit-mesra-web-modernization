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
    backgroundColor: "#0B1621",
    borderColor: "rgba(110, 137, 159, 0.16)",
    borderWidth: 1,
    borderRadius: theme.radii.md,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
  },
  disclosureTitle: {
    ...theme.typography.caption,
    fontWeight: "700",
    color: "#F4F7FA",
    letterSpacing: 0.8,
  },
  disclosureText: {
    ...theme.typography.caption,
    color: "#8FA3B6",
    lineHeight: 18,
  },
  headerBox: {
    gap: theme.spacing.xs,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: "#55DEFA",
  },
  title: {
    ...theme.typography.title,
    color: "#F4F7FA",
  },
  description: {
    ...theme.typography.body,
    color: "#8FA3B6",
  },
});

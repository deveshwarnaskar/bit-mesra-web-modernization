import { Pressable, StyleSheet, Text, View } from "react-native";
import { openOfficialErp } from "../config/externalLinks";
import { theme } from "../theme";

export function ErpCard() {
  return (
    <View style={styles.card}>
      <Text style={styles.eyebrow}>STUDENT SERVICES</Text>
      <Text accessibilityRole="header" style={styles.title}>
        Student Login / ERP
      </Text>
      <Text style={styles.description}>
        Open the official BIT Mesra ERP portal in your device browser for student services.
      </Text>
      <Pressable
        accessibilityRole="link"
        accessibilityLabel="Student Login / ERP: Open the official BIT Mesra ERP portal in your browser (opens external website)"
        onPress={() => {
          void openOfficialErp();
        }}
        style={({ pressed }) => [
          styles.button,
          pressed && styles.buttonPressed,
        ]}
      >
        <Text style={styles.buttonText}>Open official ERP portal ↗</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.accent,
    borderWidth: 1.5,
    borderRadius: theme.radii.xl,
    padding: theme.spacing.lg,
    gap: theme.spacing.sm,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.colors.accent,
  },
  title: {
    ...theme.typography.title,
    fontSize: 22,
    lineHeight: 28,
    color: theme.colors.heading,
  },
  description: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
  },
  button: {
    backgroundColor: theme.colors.accent,
    borderRadius: theme.radii.md,
    paddingVertical: theme.spacing.md,
    paddingHorizontal: theme.spacing.lg,
    minHeight: 48,
    alignItems: "center",
    justifyContent: "center",
    marginTop: theme.spacing.xs,
  },
  buttonPressed: {
    backgroundColor: theme.colors.accentHover,
  },
  buttonText: {
    ...theme.typography.cardTitle,
    color: theme.colors.accentContrast,
    fontWeight: "700",
  },
});

import { StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

interface UpdateEmptyStateProps {
  readonly message?: string;
}

export function UpdateEmptyState({
  message = "No records found in public content snapshot.",
}: UpdateEmptyStateProps) {
  return (
    <View style={styles.container}>
      <Text accessibilityRole="header" style={styles.title}>
        No Content Available
      </Text>
      <Text style={styles.message}>{message}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    padding: theme.spacing.xl,
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    alignItems: "center",
    gap: theme.spacing.sm,
    marginVertical: theme.spacing.md,
  },
  title: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
  },
  message: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
    textAlign: "center",
  },
});

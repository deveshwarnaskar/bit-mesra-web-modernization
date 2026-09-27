import { StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

export interface AcademicEmptyStateProps {
  readonly message?: string;
}

export function AcademicEmptyState({
  message = "No items found in this catalog collection.",
}: AcademicEmptyStateProps) {
  return (
    <View style={styles.container} accessible accessibilityLabel={message}>
      <Text style={styles.title}>No Content Available</Text>
      <Text style={styles.message}>{message}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.xl,
    alignItems: "center",
    justifyContent: "center",
    gap: theme.spacing.xs,
  },
  title: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
  },
  message: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
    textAlign: "center",
  },
});

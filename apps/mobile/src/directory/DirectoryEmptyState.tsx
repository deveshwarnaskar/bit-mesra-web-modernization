import { StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

export interface DirectoryEmptyStateProps {
  readonly message?: string;
}

export function DirectoryEmptyState({
  message = "No directory records available in fixture repository.",
}: DirectoryEmptyStateProps) {
  return (
    <View style={styles.container}>
      <Text style={styles.icon}>📋</Text>
      <Text style={styles.title}>Directory Empty</Text>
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
    justifyContent: "center",
    gap: theme.spacing.sm,
  },
  icon: {
    fontSize: 32,
  },
  title: {
    ...theme.typography.subtitle,
    color: theme.colors.heading,
  },
  message: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
    textAlign: "center",
  },
});

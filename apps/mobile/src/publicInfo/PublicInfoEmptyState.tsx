import { StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

export interface PublicInfoEmptyStateProps {
  readonly message?: string;
}

export function PublicInfoEmptyState({
  message = "Public information is currently unavailable in the repository.",
}: PublicInfoEmptyStateProps) {
  return (
    <View style={styles.container}>
      <Text style={styles.title}>No Records Found</Text>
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
    marginVertical: theme.spacing.md,
  },
  title: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
    marginBottom: theme.spacing.xs,
  },
  message: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
    textAlign: "center",
  },
});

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
    backgroundColor: "rgba(35,27,82,0.92)",
    borderColor: "rgba(128,104,240,0.30)",
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    alignItems: "center",
    gap: theme.spacing.sm,
    marginVertical: theme.spacing.md,
  },
  title: {
    ...theme.typography.cardTitle,
    color: "#FFF8F3",
  },
  message: {
    ...theme.typography.body,
    color: "#766B70",
    textAlign: "center",
  },
});

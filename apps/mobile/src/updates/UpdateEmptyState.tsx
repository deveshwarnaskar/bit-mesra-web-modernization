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
    backgroundColor: "rgba(255,253,250,0.96)",
    borderColor: "rgba(132,119,120,0.30)",
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    alignItems: "center",
    gap: theme.spacing.sm,
    marginVertical: theme.spacing.md,
  },
  title: {
    ...theme.typography.cardTitle,
    color: "#2C2225",
  },
  message: {
    ...theme.typography.body,
    color: "#766B70",
    textAlign: "center",
  },
});

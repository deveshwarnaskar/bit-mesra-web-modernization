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
    backgroundColor: "rgba(255,218,193,0.87)",
    borderColor: "rgba(96,60,97,0.28)",
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    alignItems: "center",
    gap: theme.spacing.sm,
    marginVertical: theme.spacing.md,
  },
  title: {
    ...theme.typography.cardTitle,
    color: "#282A4B",
  },
  message: {
    ...theme.typography.body,
    color: "#766B70",
    textAlign: "center",
  },
});

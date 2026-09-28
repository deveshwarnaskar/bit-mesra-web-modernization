import { StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

interface StatItem {
  readonly label: string;
  readonly value: number;
}

interface UpdatesStatStripProps {
  readonly stats: readonly StatItem[];
}

export function UpdatesStatStrip({ stats }: UpdatesStatStripProps) {
  return (
    <View style={styles.container}>
      {stats.map((stat) => (
        <View key={stat.label} style={styles.statBox}>
          <Text style={styles.value}>{stat.value}</Text>
          <Text style={styles.label}>{stat.label}</Text>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.md,
    marginBottom: theme.spacing.md,
  },
  statBox: {
    flex: 1,
    alignItems: "center",
  },
  value: {
    ...theme.typography.title,
    fontSize: 20,
    color: theme.colors.accent,
  },
  label: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
});

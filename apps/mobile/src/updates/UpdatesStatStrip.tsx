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
    backgroundColor: "#FFFDFC",
    borderColor: "rgba(132,119,120,0.30)",
    borderWidth: 1,
    borderRadius: 18,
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
    color: "#A3263B",
  },
  label: {
    ...theme.typography.caption,
    color: "#675E62",
  },
});

import { type Href, Link } from "expo-router";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import type { SearchResult } from "./searchModel";

const TYPE_LABELS: Record<SearchResult["entityType"], string> = {
  campus: "Campus",
  department: "Department",
  program: "Program",
  person: "Person",
  notice: "Notice",
  event: "Event",
  news: "News",
  achievement: "Achievement",
  publication: "Publication",
  document: "Document",
  "generic-page": "Page",
};

export function SearchResultCard({ result }: { readonly result: SearchResult }) {
  return (
    <Link href={result.route as Href} asChild>
      <Pressable
        accessibilityRole="link"
        accessibilityLabel={TYPE_LABELS[result.entityType] + ": " + result.title}
        style={({ pressed }) => [styles.card, pressed && styles.pressed]}
      >
        <View style={styles.topRow}>
          <Text style={styles.type}>
            {TYPE_LABELS[result.entityType].toUpperCase()}
          </Text>
          <Text aria-hidden style={styles.arrow}>→</Text>
        </View>
        <Text style={styles.title}>{result.title}</Text>
        {result.summary ? <Text style={styles.summary}>{result.summary}</Text> : null}
        <Text style={styles.destination}>Open {result.route}</Text>
      </Pressable>
    </Link>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.sm,
  },
  pressed: { opacity: 0.72 },
  topRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  type: { ...theme.typography.eyebrow, color: theme.colors.accent },
  arrow: { fontSize: 20, color: theme.colors.accent },
  title: { ...theme.typography.cardTitle, color: theme.colors.heading },
  summary: { ...theme.typography.body, color: theme.colors.textMuted },
  destination: { ...theme.typography.caption, color: theme.colors.accent },
});

import { Link, type Href } from "expo-router";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { PUBLIC_ROUTES } from "../navigation/publicRoutes";
import { theme } from "../theme";

const FEATURED_ROUTE_PATHS = [
  "/academics",
  "/notices",
  "/news-events",
  "/directory",
  "/campuses",
] as const;

export const QUICK_NAV_ROUTES = PUBLIC_ROUTES.filter((route) =>
  (FEATURED_ROUTE_PATHS as readonly string[]).includes(route.path),
);

export function QuickLinks() {
  return (
    <View style={styles.grid}>
      {QUICK_NAV_ROUTES.map((route, index) => (
        <Link
          key={route.path}
          href={route.path as Href}
          asChild
          accessibilityRole="link"
        >
          <Pressable
            accessibilityRole="link"
            accessibilityLabel={
              route.label + " quick action: " + route.description
            }
            style={({ pressed }) => [
              styles.card,
              pressed && styles.cardPressed,
            ]}
          >
            <View style={styles.cardHeader}>
              <Text style={styles.index}>
                {String(index + 1).padStart(2, "0")}
              </Text>
              <Text aria-hidden={true} style={styles.arrow}>
                ↗
              </Text>
            </View>
            <View style={styles.copy}>
              <Text style={styles.eyebrow}>
                {(route.eyebrow || "PUBLIC").toUpperCase()}
              </Text>
              <Text style={styles.title}>{route.label}</Text>
              <Text style={styles.description} numberOfLines={2}>
                {route.description}
              </Text>
            </View>
          </Pressable>
        </Link>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  grid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: theme.spacing.md,
  },
  card: {
    flexGrow: 1,
    flexBasis: "46%",
    minWidth: 150,
    minHeight: 188,
    backgroundColor: theme.home.panel,
    borderColor: theme.home.hairline,
    borderWidth: 1,
    borderRadius: theme.radii.xl,
    padding: theme.spacing.md,
    justifyContent: "space-between",
    gap: theme.spacing.md,
  },
  cardPressed: {
    opacity: 0.78,
    transform: [{ scale: 0.985 }],
  },
  cardHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  index: {
    fontSize: 28,
    lineHeight: 30,
    fontWeight: "800",
    color: "rgba(248,251,255,0.14)",
  },
  arrow: {
    fontSize: 20,
    color: theme.home.cyan,
    fontWeight: "700",
  },
  copy: {
    gap: 5,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.home.textMuted,
    fontSize: 9,
  },
  title: {
    ...theme.typography.cardTitle,
    color: theme.home.text,
    fontSize: 18,
  },
  description: {
    ...theme.typography.caption,
    color: theme.home.textMuted,
  },
});

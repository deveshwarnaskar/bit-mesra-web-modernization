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

export const QUICK_NAV_ROUTES = PUBLIC_ROUTES.filter((r) =>
  (FEATURED_ROUTE_PATHS as readonly string[]).includes(r.path),
);

export function QuickLinks() {
  return (
    <View style={styles.grid}>
      {QUICK_NAV_ROUTES.map((route) => (
        <Link
          key={route.path}
          href={route.path as Href}
          asChild
          accessibilityRole="link"
        >
          <Pressable
            accessibilityRole="link"
            accessibilityLabel={`${route.label} quick action: ${route.description}`}
            style={({ pressed }) => [
              styles.card,
              pressed && styles.cardPressed,
            ]}
          >
            <View style={styles.cardHeader}>
              {route.eyebrow && (
                <Text style={styles.eyebrow}>{route.eyebrow.toUpperCase()}</Text>
              )}
              <Text aria-hidden={true} style={styles.arrow}>
                →
              </Text>
            </View>
            <Text style={styles.title}>{route.label}</Text>
            <Text style={styles.description} numberOfLines={2}>
              {route.description}
            </Text>
          </Pressable>
        </Link>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  grid: {
    gap: theme.spacing.md,
  },
  card: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    minHeight: 80,
    justifyContent: "center",
    gap: 4,
  },
  cardPressed: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.borderStrong,
  },
  cardHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.colors.textMuted,
    fontSize: 11,
  },
  arrow: {
    fontSize: 16,
    color: theme.colors.accent,
    fontWeight: "700",
  },
  title: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
  },
  description: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
});

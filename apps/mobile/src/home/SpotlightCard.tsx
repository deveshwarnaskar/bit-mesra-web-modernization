import { Link, type Href } from "expo-router";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

interface SpotlightCardProps {
  readonly eyebrow?: string;
  readonly title: string;
  readonly summary?: string;
  readonly badge?: string;
  readonly routePath?: string;
  readonly routeLabel?: string;
}

export function SpotlightCard({
  eyebrow,
  title,
  summary,
  badge,
  routePath,
  routeLabel,
}: SpotlightCardProps) {
  const cardContent = (
    <View style={styles.card}>
      <View style={styles.topGlow} aria-hidden={true} />
      <View style={styles.headerRow}>
        {eyebrow ? (
          <Text style={styles.eyebrow}>{eyebrow.toUpperCase()}</Text>
        ) : null}
        {badge ? (
          <View style={styles.badge}>
            <Text style={styles.badgeText}>{badge}</Text>
          </View>
        ) : null}
      </View>
      <Text style={styles.title}>{title}</Text>
      {summary ? (
        <Text style={styles.summary} numberOfLines={3}>
          {summary}
        </Text>
      ) : null}
      {routePath && routeLabel ? (
        <View style={styles.actionRow}>
          <Text style={styles.actionText}>{routeLabel} ↗</Text>
        </View>
      ) : null}
    </View>
  );

  if (routePath) {
    return (
      <Link href={routePath as Href} asChild accessibilityRole="link">
        <Pressable
          accessibilityRole="link"
          accessibilityLabel={
            (eyebrow ? eyebrow + ": " : "") +
            title +
            ". " +
            (routeLabel || "View section")
          }
          style={({ pressed }) => [pressed && styles.pressed]}
        >
          {cardContent}
        </Pressable>
      </Link>
    );
  }

  return cardContent;
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: theme.home.panel,
    borderColor: theme.home.hairline,
    borderWidth: 1,
    borderRadius: theme.radii.xl,
    padding: theme.spacing.lg,
    gap: theme.spacing.sm,
    overflow: "hidden",
  },
  topGlow: {
    position: "absolute",
    width: 140,
    height: 140,
    borderRadius: 70,
    backgroundColor: theme.home.cyanSoft,
    right: -50,
    top: -70,
  },
  pressed: {
    opacity: 0.8,
    transform: [{ scale: 0.99 }],
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    gap: theme.spacing.sm,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.home.cyan,
    fontSize: 10,
    flexShrink: 1,
  },
  badge: {
    backgroundColor: "rgba(91,124,255,0.16)",
    borderRadius: theme.radii.pill,
    borderWidth: 1,
    borderColor: theme.home.hairline,
    paddingHorizontal: 9,
    paddingVertical: 4,
    maxWidth: "48%",
  },
  badgeText: {
    ...theme.typography.caption,
    fontSize: 10,
    color: theme.home.electricBright,
    fontWeight: "600",
  },
  title: {
    ...theme.typography.cardTitle,
    color: theme.home.text,
    fontSize: 19,
    lineHeight: 25,
  },
  summary: {
    ...theme.typography.body,
    fontSize: 14,
    lineHeight: 21,
    color: theme.home.textMuted,
  },
  actionRow: {
    marginTop: theme.spacing.xs,
    alignSelf: "flex-start",
  },
  actionText: {
    ...theme.typography.caption,
    color: theme.home.cyan,
    fontWeight: "700",
  },
});

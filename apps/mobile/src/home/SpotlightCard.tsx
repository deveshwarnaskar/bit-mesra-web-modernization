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
      <View style={styles.headerRow}>
        {eyebrow && <Text style={styles.eyebrow}>{eyebrow.toUpperCase()}</Text>}
        {badge && (
          <View style={styles.badge}>
            <Text style={styles.badgeText}>{badge}</Text>
          </View>
        )}
      </View>
      <Text style={styles.title}>{title}</Text>
      {summary && (
        <Text style={styles.summary} numberOfLines={3}>
          {summary}
        </Text>
      )}
      {routePath && routeLabel && (
        <View style={styles.actionRow}>
          <Text style={styles.actionText}>{routeLabel} →</Text>
        </View>
      )}
    </View>
  );

  if (routePath) {
    return (
      <Link href={routePath as Href} asChild accessibilityRole="link">
        <Pressable
          accessibilityRole="link"
          accessibilityLabel={`${eyebrow ? `${eyebrow}: ` : ""}${title}. ${routeLabel || "View section"}`}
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
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
  },
  pressed: {
    opacity: 0.85,
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.colors.textMuted,
    fontSize: 11,
  },
  badge: {
    backgroundColor: theme.colors.statusNoticeBg,
    borderRadius: theme.radii.sm,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  badgeText: {
    ...theme.typography.caption,
    fontSize: 11,
    color: theme.colors.statusNoticeText,
    fontWeight: "600",
  },
  title: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
  },
  summary: {
    ...theme.typography.body,
    fontSize: 14,
    lineHeight: 20,
    color: theme.colors.textMuted,
  },
  actionRow: {
    marginTop: theme.spacing.xs,
    alignSelf: "flex-start",
  },
  actionText: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    fontWeight: "600",
  },
});

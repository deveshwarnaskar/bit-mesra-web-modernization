import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import type {
  EventPresentationModel,
  NewsPresentationModel,
  NoticePresentationModel,
} from "./updatesModel";

interface UpdateCardProps {
  readonly item:
    | NoticePresentationModel
    | NewsPresentationModel
    | EventPresentationModel;
  readonly kind: "notice" | "news" | "event";
  readonly onSelect: () => void;
}

export function UpdateCard({ item, kind, onSelect }: UpdateCardProps) {
  const getBadgeLabel = () => {
    if (kind === "notice") {
      const notice = item as NoticePresentationModel;
      return notice.noticeNumber || notice.sourceDateLabel || "Notice";
    }
    if (kind === "news") {
      const news = item as NewsPresentationModel;
      return news.sourceDateLabel || "News";
    }
    const event = item as EventPresentationModel;
    return event.locationLabel || event.location || "Event";
  };

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`View details for ${item.title}`}
      onPress={onSelect}
      style={({ pressed }) => [
        styles.card,
        pressed && styles.cardPressed,
      ]}
    >
      <View style={styles.badgeRow}>
        <Text style={styles.badge}>{getBadgeLabel()}</Text>
      </View>
      <Text accessibilityRole="header" style={styles.title}>
        {item.title}
      </Text>
      {item.summary ? (
        <Text style={styles.summary}>{item.summary}</Text>
      ) : null}
      <Text style={styles.actionText}>View Full Notice / Details →</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: "rgba(21,16,47,0.92)",
    borderColor: "rgba(124,58,237,0.30)",
    borderWidth: 1,
    borderRadius: 18,
    padding: theme.spacing.lg,
    gap: theme.spacing.sm,
    marginBottom: theme.spacing.md,
    minHeight: 48,
  },
  cardPressed: {
    borderColor: "#FF3D8D",
    backgroundColor: "rgba(255,61,141,0.14)",
  },
  badgeRow: {
    flexDirection: "row",
    alignItems: "center",
  },
  badge: {
    ...theme.typography.caption,
    color: "#FF3D8D",
    fontWeight: "700",
    backgroundColor: "rgba(255,61,141,0.14)",
    paddingHorizontal: theme.spacing.sm,
    paddingVertical: 2,
    borderRadius: theme.radii.sm,
  },
  title: {
    ...theme.typography.cardTitle,
    color: "#F8F4FF",
  },
  summary: {
    ...theme.typography.body,
    color: "#B8AED0",
  },
  actionText: {
    ...theme.typography.caption,
    color: "#FF3D8D",
    fontWeight: "600",
    marginTop: theme.spacing.xs,
  },
});

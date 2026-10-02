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
    backgroundColor: "#FFFDF9",
    borderColor: "#DED3C5",
    borderWidth: 1,
    borderRadius: 18,
    padding: theme.spacing.lg,
    gap: theme.spacing.sm,
    marginBottom: theme.spacing.md,
    minHeight: 48,
  },
  cardPressed: {
    borderColor: "#7A2635",
    backgroundColor: "#F3E8E2",
  },
  badgeRow: {
    flexDirection: "row",
    alignItems: "center",
  },
  badge: {
    ...theme.typography.caption,
    color: "#7A2635",
    fontWeight: "700",
    backgroundColor: "#F3E8E2",
    paddingHorizontal: theme.spacing.sm,
    paddingVertical: 2,
    borderRadius: theme.radii.sm,
  },
  title: {
    ...theme.typography.cardTitle,
    color: "#17212B",
  },
  summary: {
    ...theme.typography.body,
    color: "#5B6670",
  },
  actionText: {
    ...theme.typography.caption,
    color: "#7A2635",
    fontWeight: "600",
    marginTop: theme.spacing.xs,
  },
});

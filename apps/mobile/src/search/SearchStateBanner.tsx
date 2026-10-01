import { StyleSheet, Text, View } from "react-native";
import type { ContentRuntimeState } from "../runtime/contentState";
import { theme } from "../theme";

const COPY: Record<ContentRuntimeState, { title: string; body: string }> = {
  loading: {
    title: "Loading public content",
    body: "Preparing the local public-information index.",
  },
  ready: {
    title: "Public search ready",
    body: "Search uses the app content repository and does not require sign-in data.",
  },
  "offline-cached": {
    title: "Offline mode",
    body: "Cached public content remains searchable. Protected services stay external.",
  },
  "offline-empty": {
    title: "Offline with no cached content",
    body: "Reconnect before loading public content for the first time.",
  },
  error: {
    title: "Content unavailable",
    body: "The public-content repository could not be prepared safely.",
  },
};

export function SearchStateBanner(
  { state }: { readonly state: ContentRuntimeState }
) {
  const copy = COPY[state];
  return (
    <View
      accessible
      accessibilityRole="summary"
      accessibilityLabel={copy.title + ". " + copy.body}
      style={styles.banner}
    >
      <Text style={styles.title}>{copy.title}</Text>
      <Text style={styles.body}>{copy.body}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    backgroundColor: theme.colors.statusNoticeBg,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
  },
  title: {
    ...theme.typography.cardTitle,
    color: theme.colors.statusNoticeText,
  },
  body: {
    ...theme.typography.caption,
    color: theme.colors.text,
  },
});

import { Link } from "expo-router";
import { useMemo, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import {
  NoticeDetail,
  UpdateCard,
  UpdateEmptyState,
  UpdatesHeader,
  UpdatesStatStrip,
  createPublicUpdatesViewModel,
} from "../src/updates";
import { theme } from "../src/theme";

export default function NoticesScreen() {
  const [selectedNoticeId, setSelectedNoticeId] = useState<string | null>(null);

  const viewModel = useMemo(() => {
    const repository = createDefaultContentRepository();
    return createPublicUpdatesViewModel(repository);
  }, []);

  const selectedNotice = useMemo(() => {
    if (!selectedNoticeId) return null;
    return viewModel.notices.find((n) => n.id === selectedNoticeId) || null;
  }, [selectedNoticeId, viewModel.notices]);

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.container}>
      <View style={styles.homeLinkContainer}>
        <Link href="/" style={styles.homeLink} accessibilityRole="link">
          ← Return to Home
        </Link>
      </View>

      <UpdatesHeader
        title="Official Notices"
        eyebrow="Disclosures"
        description="Official administrative announcements, circulars, and institutional disclosures."
      />

      <UpdatesStatStrip
        stats={[
          { label: "Active Notices", value: viewModel.noticeCount },
          { label: "Public Records", value: viewModel.noticeCount },
        ]}
      />

      {selectedNotice ? (
        <NoticeDetail
          notice={selectedNotice}
          onBack={() => setSelectedNoticeId(null)}
        />
      ) : viewModel.notices.length === 0 ? (
        <UpdateEmptyState message="No official notices currently listed in repository." />
      ) : (
        <View style={styles.listContainer}>
          {viewModel.notices.map((notice) => (
            <UpdateCard
              key={notice.id}
              item={notice}
              kind="notice"
              onSelect={() => setSelectedNoticeId(notice.id)}
            />
          ))}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: theme.colors.background,
  },
  container: {
    padding: theme.spacing.lg,
  },
  homeLinkContainer: {
    marginBottom: theme.spacing.md,
  },
  homeLink: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    fontWeight: "700",
  },
  listContainer: {
    gap: theme.spacing.sm,
  },
});

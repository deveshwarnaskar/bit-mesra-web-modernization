import { Link } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useMemo, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import { theme } from "../src/theme";
import {
  DocumentCard,
  DocumentDetail,
  EventDetail,
  NewsDetail,
  UpdateCard,
  UpdateEmptyState,
  UpdatesHeader,
  UpdatesStatStrip,
  createPublicUpdatesViewModel,
} from "../src/updates";

type UpdateTab = "news" | "events" | "documents";

export default function NewsEventsScreen() {
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const viewModel = useMemo(
    () => createPublicUpdatesViewModel(repository),
    [repository]
  );

  const [activeTab, setActiveTab] = useState<UpdateTab>("news");
  const [selectedNewsId, setSelectedNewsId] = useState<string | null>(null);
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);
  const [selectedDocumentId, setSelectedDocumentId] = useState<string | null>(
    null
  );

  const selectedNews =
    viewModel.news.find((item) => item.id === selectedNewsId) ?? null;
  const selectedEvent =
    viewModel.events.find((item) => item.id === selectedEventId) ?? null;
  const selectedDocument =
    viewModel.documents.find((item) => item.id === selectedDocumentId) ?? null;

  const handleTabChange = (tab: UpdateTab) => {
    setActiveTab(tab);
    setSelectedNewsId(null);
    setSelectedEventId(null);
    setSelectedDocumentId(null);
  };

  return (
    <SafeAreaView style={styles.safeArea} edges={["left", "right", "bottom"]}>
      <ScrollView
        contentContainerStyle={styles.container}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.homeLinkContainer}>
          <Link href="/" style={styles.homeLink} accessibilityRole="link">
            ← Return to Home
          </Link>
        </View>

        <UpdatesHeader
          title="News, Events & Documents"
          eyebrow="Happenings"
          description="Browse public news, events, and documents from the shared content repository."
        />

        <UpdatesStatStrip
          stats={[
            { label: "News", value: viewModel.newsCount },
            { label: "Events", value: viewModel.eventCount },
            { label: "Documents", value: viewModel.documentCount },
          ]}
        />

        <View
          style={styles.tabsContainer}
          accessibilityRole="tablist"
          accessibilityLabel="Public updates categories"
        >
          <Pressable
            accessibilityRole="tab"
            accessibilityState={{ selected: activeTab === "news" }}
            accessibilityLabel={"News (" + viewModel.newsCount + ")"}
            onPress={() => handleTabChange("news")}
            style={[
              styles.tabButton,
              activeTab === "news" && styles.tabButtonActive,
            ]}
          >
            <Text
              style={[
                styles.tabText,
                activeTab === "news" && styles.tabTextActive,
              ]}
            >
              News ({viewModel.newsCount})
            </Text>
          </Pressable>

          <Pressable
            accessibilityRole="tab"
            accessibilityState={{ selected: activeTab === "events" }}
            accessibilityLabel={"Events (" + viewModel.eventCount + ")"}
            onPress={() => handleTabChange("events")}
            style={[
              styles.tabButton,
              activeTab === "events" && styles.tabButtonActive,
            ]}
          >
            <Text
              style={[
                styles.tabText,
                activeTab === "events" && styles.tabTextActive,
              ]}
            >
              Events ({viewModel.eventCount})
            </Text>
          </Pressable>

          <Pressable
            accessibilityRole="tab"
            accessibilityState={{ selected: activeTab === "documents" }}
            accessibilityLabel={"Documents (" + viewModel.documentCount + ")"}
            onPress={() => handleTabChange("documents")}
            style={[
              styles.tabButton,
              activeTab === "documents" && styles.tabButtonActive,
            ]}
          >
            <Text
              style={[
                styles.tabText,
                activeTab === "documents" && styles.tabTextActive,
              ]}
            >
              Documents ({viewModel.documentCount})
            </Text>
          </Pressable>
        </View>

        {activeTab === "news" ? (
          selectedNews ? (
            <NewsDetail
              newsItem={selectedNews}
              onBack={() => setSelectedNewsId(null)}
            />
          ) : viewModel.news.length === 0 ? (
            <UpdateEmptyState message="No news records available in the fixture repository." />
          ) : (
            <View style={styles.listContainer}>
              {viewModel.news.map((item) => (
                <UpdateCard
                  key={item.id}
                  item={item}
                  kind="news"
                  onSelect={() => setSelectedNewsId(item.id)}
                />
              ))}
            </View>
          )
        ) : null}

        {activeTab === "events" ? (
          selectedEvent ? (
            <EventDetail
              event={selectedEvent}
              onBack={() => setSelectedEventId(null)}
            />
          ) : viewModel.events.length === 0 ? (
            <UpdateEmptyState message="No event records available in the fixture repository." />
          ) : (
            <View style={styles.listContainer}>
              {viewModel.events.map((item) => (
                <UpdateCard
                  key={item.id}
                  item={item}
                  kind="event"
                  onSelect={() => setSelectedEventId(item.id)}
                />
              ))}
            </View>
          )
        ) : null}

        {activeTab === "documents" ? (
          selectedDocument ? (
            <DocumentDetail
              document={selectedDocument}
              onBack={() => setSelectedDocumentId(null)}
            />
          ) : viewModel.documents.length === 0 ? (
            <UpdateEmptyState message="No public documents available in the fixture repository." />
          ) : (
            <View style={styles.listContainer}>
              {viewModel.documents.map((document) => (
                <DocumentCard
                  key={document.id}
                  document={document}
                  onSelect={() => setSelectedDocumentId(document.id)}
                />
              ))}
            </View>
          )
        ) : null}
      </ScrollView>
      <StatusBar style="dark" />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: theme.colors.background,
  },
  container: {
    paddingHorizontal: theme.spacing.lg,
    paddingVertical: theme.spacing.lg,
    gap: theme.spacing.md,
    maxWidth: 640,
    width: "100%",
    alignSelf: "center",
  },
  homeLinkContainer: {
    marginBottom: theme.spacing.xs,
  },
  homeLink: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    fontWeight: "700",
  },
  tabsContainer: {
    flexDirection: "row",
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: 4,
    gap: 4,
  },
  tabButton: {
    flex: 1,
    paddingVertical: theme.spacing.sm,
    paddingHorizontal: theme.spacing.xs,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: theme.radii.md,
    minHeight: 48,
  },
  tabButtonActive: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
  },
  tabText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
    fontWeight: "600",
    textAlign: "center",
  },
  tabTextActive: {
    color: theme.colors.accent,
    fontWeight: "700",
  },
  listContainer: {
    gap: theme.spacing.sm,
  },
});

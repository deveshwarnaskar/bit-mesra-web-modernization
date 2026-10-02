import { useMemo, useState } from "react";
import { LinearGradient } from "expo-linear-gradient";
import {
  ImageBackground,
  Image,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import ADROSONIC_IMAGE from "../assets/home/adrosonic.jpg";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import { UPCOMING_EVENT_HIGHLIGHTS } from "../src/home/currentHighlights";
import {
  DocumentCard,
  DocumentDetail,
  NewsDetail,
  UpdateCard,
  UpdateEmptyState,
  createPublicUpdatesViewModel,
} from "../src/updates";

type UpdateTab = "events" | "news" | "documents";

export default function NewsEventsScreen() {
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const viewModel = useMemo(() => createPublicUpdatesViewModel(repository), [repository]);
  const [activeTab, setActiveTab] = useState<UpdateTab>("events");
  const [selectedNewsId, setSelectedNewsId] = useState<string | null>(null);
  const [selectedDocumentId, setSelectedDocumentId] = useState<string | null>(null);

  const selectedNews = viewModel.news.find((item) => item.id === selectedNewsId) ?? null;
  const selectedDocument = viewModel.documents.find((item) => item.id === selectedDocumentId) ?? null;

  const changeTab = (tab: UpdateTab) => {
    setActiveTab(tab);
    setSelectedNewsId(null);
    setSelectedDocumentId(null);
  };

  return (
    <SafeAreaView style={styles.safeArea} edges={["left", "right"]}>
      <Image source={ADROSONIC_IMAGE} resizeMode="cover" blurRadius={8} style={styles.backdrop} />
      <LinearGradient colors={["rgba(39,16,82,0.66)", "rgba(15,14,56,0.90)", "#080D2B"]} style={StyleSheet.absoluteFill} pointerEvents="none" />
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <View style={styles.header}>
          <Text style={styles.eyebrow}>02 / EVENTS · BIT MESRA</Text>
          <Text accessibilityRole="header" style={styles.title}>The campus is alive.</Text>
          <Text style={styles.subtitle}>Current events, institute news and public documents.</Text>
        </View>

        <View accessibilityRole="tablist" style={styles.tabs}>
          {(["events", "news", "documents"] as const).map((tab) => (
            <Pressable
              key={tab}
              accessibilityRole="tab"
              accessibilityState={{ selected: activeTab === tab }}
              onPress={() => changeTab(tab)}
              style={[styles.tab, activeTab === tab && styles.tabActive]}
            >
              <Text style={[styles.tabText, activeTab === tab && styles.tabTextActive]}>
                {tab === "events" ? "Events" : tab === "news" ? "News" : "Docs"}
              </Text>
            </Pressable>
          ))}
        </View>

        {activeTab === "events" ? (
          <View style={styles.eventSection}>
            <ImageBackground
              source={ADROSONIC_IMAGE}
              resizeMode="cover"
              style={styles.currentEvent}
              imageStyle={styles.currentEventImage}
            >
              <View style={styles.eventScrim} />
              <View style={styles.currentEventCopy}>
                <Text style={styles.currentLabel}>CURRENT · 03–04 OCT 2026</Text>
                <Text style={styles.currentTitle}>ADROSONIC BUILD</Text>
                <Text style={styles.currentMeta}>24-Hour Student Hackathon · BIT Mesra</Text>
              </View>
            </ImageBackground>

            <View style={styles.upNextHeader}>
              <Text style={styles.sectionLabel}>UP NEXT</Text>
              <Text style={styles.verified}>OFFICIAL CALENDAR · REVIEWED 02 OCT</Text>
            </View>

            <View style={styles.eventList}>
              {UPCOMING_EVENT_HIGHLIGHTS.slice(1).map((event) => (
                <View key={event.date + "-" + event.title} style={styles.eventRow}>
                  <View style={styles.dateBox}>
                    <Text style={styles.dateText}>{event.date}</Text>
                  </View>
                  <View style={styles.eventCopy}>
                    <Text style={styles.eventTitle}>{event.title}</Text>
                    <Text style={styles.eventMeta}>{event.meta}</Text>
                  </View>
                </View>
              ))}
            </View>

            {viewModel.events.length > 0 ? (
              <View style={styles.snapshotBlock}>
                <Text style={styles.sectionLabel}>MORE PUBLIC EVENTS</Text>
                {viewModel.events.slice(0, 4).map((item) => (
                  <UpdateCard key={item.id} item={item} kind="event" onSelect={() => {}} />
                ))}
              </View>
            ) : null}
          </View>
        ) : null}

        {activeTab === "news" ? (
          selectedNews ? (
            <NewsDetail newsItem={selectedNews} onBack={() => setSelectedNewsId(null)} />
          ) : viewModel.news.length > 0 ? (
            <View style={styles.list}>
              {viewModel.news.map((item) => (
                <UpdateCard key={item.id} item={item} kind="news" onSelect={() => setSelectedNewsId(item.id)} />
              ))}
            </View>
          ) : (
            <UpdateEmptyState message="No public news is available in the current snapshot." />
          )
        ) : null}

        {activeTab === "documents" ? (
          selectedDocument ? (
            <DocumentDetail document={selectedDocument} onBack={() => setSelectedDocumentId(null)} />
          ) : viewModel.documents.length > 0 ? (
            <View style={styles.list}>
              {viewModel.documents.map((document) => (
                <DocumentCard key={document.id} document={document} onSelect={() => setSelectedDocumentId(document.id)} />
              ))}
            </View>
          ) : (
            <UpdateEmptyState message="No public documents are available in the current snapshot." />
          )
        ) : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#080D2B" },
  backdrop: { position: "absolute", width: "100%", height: "100%", opacity: 0.65 },
  content: { padding: 18, paddingBottom: 30, gap: 16 },
  header: { gap: 5 },
  eyebrow: { color: "#79E9FF", fontSize: 9, fontWeight: "900", letterSpacing: 1.2 },
  title: { color: "#FFFFFF", fontSize: 31, lineHeight: 35, fontWeight: "900", letterSpacing: -0.7 },
  subtitle: { color: "#C4CEEA", fontSize: 12, lineHeight: 17 },
  tabs: { flexDirection: "row", padding: 4, borderRadius: 18, backgroundColor: "#0A1420", borderWidth: 1, borderColor: "rgba(131, 226, 255, 0.31)" },
  tab: { flex: 1, minHeight: 42, borderRadius: 14, alignItems: "center", justifyContent: "center" },
  tabActive: { backgroundColor: "rgba(103, 221, 255, 0.18)" },
  tabText: { color: "#C4CEEA", fontSize: 11, fontWeight: "700" },
  tabTextActive: { color: "#79E9FF" },
  eventSection: { gap: 14 },
  currentEvent: { height: 235, overflow: "hidden", borderRadius: 24, justifyContent: "flex-end",
    borderWidth: 1, borderColor: "rgba(255,190,236,0.60)" },
  currentEventImage: { borderRadius: 24 },
  eventScrim: { position: "absolute", left: 0, right: 0, top: 0, bottom: 0, backgroundColor: "rgba(45, 17, 23, 0.46)" },
  currentEventCopy: { padding: 17, gap: 5 },
  currentLabel: { color: "#79E9FF", fontSize: 9, fontWeight: "900", letterSpacing: 0.8 },
  currentTitle: { color: "#FFFFFF", fontSize: 24, lineHeight: 28, fontWeight: "900" },
  currentMeta: { color: "#F7EFE8", fontSize: 11, fontWeight: "600" },
  upNextHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  sectionLabel: { color: "#79E9FF", fontSize: 9, fontWeight: "900", letterSpacing: 1 },
  verified: { color: "#6F8395", fontSize: 7, fontWeight: "700", letterSpacing: 0.5 },
  eventList: { gap: 8 },
  eventRow: { minHeight: 72, flexDirection: "row", alignItems: "center", gap: 12, borderRadius: 18, padding: 11, backgroundColor: "rgba(14, 21, 53, 0.88)", borderWidth: 1, borderColor: "rgba(131, 226, 255, 0.31)" },
  dateBox: { width: 78, alignSelf: "stretch", borderRadius: 13, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(85, 222, 250, 0.08)" },
  dateText: { color: "#79E9FF", fontSize: 8, lineHeight: 12, fontWeight: "900", textAlign: "center" },
  eventCopy: { flex: 1, gap: 4 },
  eventTitle: { color: "#FFFFFF", fontSize: 12, lineHeight: 16, fontWeight: "800" },
  eventMeta: { color: "#C4CEEA", fontSize: 9, lineHeight: 13 },
  snapshotBlock: { gap: 8, marginTop: 4 },
  list: { gap: 8 },
});

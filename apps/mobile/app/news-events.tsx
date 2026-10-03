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
import BITOTSAV_IMAGE from "../assets/home/story-bitotsav.jpg";
import { openPublicUrl } from "../src/config/publicExternalLinks";
import { OFFICIAL_EVENTS_URL } from "../src/config/externalLinks";
import MDP_IMAGE from "../assets/home/mdp.jpeg";
import INSPACE_IMAGE from "../assets/home/inspace.jpg";
import WOCON_IMAGE from "../assets/home/wocon.jpeg";
import {
  DocumentCard,
  DocumentDetail,
  NewsDetail,
  UpdateCard,
  UpdateEmptyState,
  mapDocumentEntity,
  mapNewsEntity,
} from "../src/updates";

type UpdateTab = "events" | "news" | "documents";
type EventPeriod = "upcoming" | "previous";

const UPCOMING = [
  { date: "03–04 OCT", endsAt: "2026-10-04", title: "ADROSONIC BUILD", meta: "24-Hour Student Hackathon · BIT Mesra", image: ADROSONIC_IMAGE },
  { date: "05–10 OCT", endsAt: "2026-10-10", title: "Empowering Hotel Leaders for Global Standards", meta: "Management Studies", image: MDP_IMAGE },
  { date: "25–30 OCT", endsAt: "2026-10-30", title: "Short-Term Skill Development Course", meta: "Space Engineering and Rocketry", image: INSPACE_IMAGE },
  { date: "11–12 DEC", endsAt: "2026-12-12", title: "Workshop on Computational Oncology", meta: "Bioengineering and Biotechnology", image: WOCON_IMAGE },
  { date: "17–18 DEC", endsAt: "2026-12-18", title: "International Conference on Communication and Smart Devices", meta: "Electronics and Communication Engg", image: null },
  { date: "07–09 JAN", endsAt: "2027-01-09", title: "IASSH Annual International Conference", meta: "Quantitative Economics and Data Science", image: null },
] as const;

// Dated entries reviewed against the official events calendar on 02 Oct 2026.
const PAST_EVENTS = [
  { date: "10–12 SEP 2026", title: "Smart Biomaterials: Electrospinning & 3D Printing", meta: "Bioengineering and Biotechnology" },
  { date: "05–06 SEP 2026", title: "Industrial Chemical Process Design with Aspen Plus", meta: "Chemical Engineering" },
  { date: "21–23 AUG 2026", title: "M.I.N.D.S – Markets, Insights, Numbers & Data Science", meta: "Quantitative Economics and Data Science" },
  { date: "21–22 AUG 2026", title: "AICTE-VAANI Seminar on AI and its Dimensions", meta: "Computer Science and Engineering" },
  { date: "05–07 AUG 2026", title: "Artificial Intelligence for Mental Healthcare", meta: "Computer Science and Engineering" },
  { date: "14–15 JUL 2026", title: "Research Colloquium RESCOL–VI", meta: "BIT Mesra" },
  { date: "06–11 JUL 2026", title: "Edge-Enabled IoT Systems for Industry 4.0", meta: "Electronics and Communication Engineering" },
  { date: "06–10 JUL 2026", title: "Emerging Trends in Statistical & Machine Learning", meta: "Quantitative Economics and Data Science" },
] as const;

export default function NewsEventsScreen() {
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const [activeTab, setActiveTab] = useState<UpdateTab>("events");
  const [eventPeriod, setEventPeriod] = useState<EventPeriod>("upcoming");
  const [visiblePastCount, setVisiblePastCount] = useState(6);
  const [visibleNewsCount, setVisibleNewsCount] = useState(24);
  const [visibleDocumentCount, setVisibleDocumentCount] = useState(24);
  const now = new Date();
  const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
  const upcoming = UPCOMING.filter((event) => event.endsAt >= today);
  const news = useMemo(() => activeTab === "news" ? repository.list("news").map((item) => mapNewsEntity(item, repository)) : [], [repository, activeTab]);
  const documents = useMemo(() => activeTab === "documents" ? repository.list("documents").map(mapDocumentEntity) : [], [repository, activeTab]);
  const [selectedNewsId, setSelectedNewsId] = useState<string | null>(null);
  const [selectedDocumentId, setSelectedDocumentId] = useState<string | null>(null);

  const selectedNews = news.find((item) => item.id === selectedNewsId) ?? null;
  const selectedDocument = documents.find((item) => item.id === selectedDocumentId) ?? null;

  const changeTab = (tab: UpdateTab) => {
    setActiveTab(tab);
    setSelectedNewsId(null);
    setSelectedDocumentId(null);
  };

  return (
    <SafeAreaView style={styles.safeArea} edges={["top", "left", "right"]}>
      <LinearGradient colors={["#811E3F","#C44359","#EC7667","#F3A17E"]} style={StyleSheet.absoluteFill} />
      <Image source={BITOTSAV_IMAGE} resizeMode="contain" style={styles.backdrop} />
      <LinearGradient colors={["rgba(145,35,60,0.02)", "rgba(204,86,89,0.02)", "#EC7667"]} style={styles.heroScrim} pointerEvents="none" />
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <View style={styles.header}>
          <Text style={styles.eyebrow}>02 / EVENTS · BIT MESRA</Text>
          <Text accessibilityRole="header" style={styles.title}>The campus is alive.</Text>
          <Text style={styles.subtitle}>What is coming up, and moments worth revisiting.</Text>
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
            <View style={styles.periodTabs}>
              {(["upcoming", "previous"] as const).map((period) => (
                <Pressable key={period} accessibilityRole="tab"
                  accessibilityState={{ selected: eventPeriod === period }}
                  onPress={() => setEventPeriod(period)}
                  style={[styles.periodTab, eventPeriod === period && styles.periodTabActive]}>
                  <Text style={[styles.tabText, eventPeriod === period && styles.tabTextActive]}>
                    {period === "upcoming" ? "Upcoming" : "Previous"}
                  </Text>
                </Pressable>
              ))}
            </View>

            {eventPeriod === "upcoming" ? (
              <>
                {upcoming[0]?.image ? (
                  <ImageBackground source={upcoming[0].image} resizeMode="cover"
                    style={styles.currentEvent} imageStyle={styles.currentEventImage}>
                    <View style={styles.eventScrim} />
                    <View style={styles.currentEventCopy}>
                      <Text style={styles.currentLabel}>UPCOMING · {upcoming[0].date} {upcoming[0].endsAt.slice(0, 4)}</Text>
                      <Text style={styles.currentTitle}>{upcoming[0].title}</Text>
                      <Text style={styles.currentMeta}>{upcoming[0].meta}</Text>
                    </View>
                  </ImageBackground>
                ) : upcoming[0] ? (
                  <View style={[styles.currentEvent, styles.currentEventPlain]}>
                    <View style={styles.currentEventCopy}>
                      <Text style={styles.currentLabel}>UPCOMING · {upcoming[0].date} {upcoming[0].endsAt.slice(0, 4)}</Text>
                      <Text style={styles.currentTitle}>{upcoming[0].title}</Text>
                      <Text style={styles.currentMeta}>{upcoming[0].meta}</Text>
                    </View>
                  </View>
                ) : <Text style={styles.emptyText}>No upcoming dates in this reviewed calendar. Check the official events page for newer listings.</Text>}
                <View style={styles.upNextHeader}>
                  <Text style={styles.sectionLabel}>ON THE CALENDAR</Text>
                  <Text style={styles.verified}>REVIEWED 02 OCT 2026</Text>
                </View>
                <View style={styles.eventList}>
                  {upcoming.slice(1).map((event) => (
                    <View key={event.endsAt} style={styles.eventRow}>
                      {event.image ? <Image source={event.image} resizeMode="cover" style={styles.eventThumb} /> : (
                        <View style={styles.dateBox}><Text style={styles.dateText}>{event.date}</Text></View>
                      )}
                      <View style={styles.eventCopy}>
                        <Text style={styles.eventTitle}>{event.title}</Text>
                        <Text style={styles.eventMeta}>{event.date} · {event.meta}</Text>
                      </View>
                    </View>
                  ))}
                </View>
              </>
            ) : (
              <>
                <ImageBackground source={BITOTSAV_IMAGE} resizeMode="cover"
                  style={styles.currentEvent} imageStyle={styles.currentEventImage}>
                  <View style={styles.eventScrim} />
                  <View style={styles.currentEventCopy}>
                    <Text style={styles.currentLabel}>CAMPUS MOMENTS · 2026</Text>
                    <Text style={styles.currentTitle}>Bitotsav 2026</Text>
                    <Text style={styles.currentMeta}>From the official BIT Mesra homepage gallery</Text>
                  </View>
                </ImageBackground>
                <Text style={styles.sectionLabel}>PREVIOUS EVENTS · PUBLIC SNAPSHOT</Text>
                <View style={styles.list}>
                  {PAST_EVENTS.slice(0, visiblePastCount).map((event) => (
                    <View key={event.date + event.title} style={styles.eventRow}>
                      <View style={styles.dateBox}><Text style={styles.dateText}>{event.date}</Text></View>
                      <View style={styles.eventCopy}>
                        <Text style={styles.eventTitle}>{event.title}</Text>
                        <Text style={styles.eventMeta}>{event.meta}</Text>
                      </View>
                    </View>
                  ))}
                </View>
                {PAST_EVENTS.length > visiblePastCount ? (
                  <Pressable accessibilityRole="button" onPress={() => setVisiblePastCount((count) => count + 8)} style={styles.loadMore}>
                    <Text style={styles.tabTextActive}>Show {Math.min(8, PAST_EVENTS.length - visiblePastCount)} more events →</Text>
                  </Pressable>
                ) : null}
              </>
            )}
            <Pressable accessibilityRole="link" onPress={() => void openPublicUrl(OFFICIAL_EVENTS_URL)} style={styles.loadMore}>
              <Text style={styles.tabTextActive}>See the official events calendar ↗</Text>
            </Pressable>
          </View>
        ) : null}

        {activeTab === "news" ? (
          selectedNews ? (
            <NewsDetail newsItem={selectedNews} onBack={() => setSelectedNewsId(null)} />
          ) : news.length > 0 ? (
            <View style={styles.list}>
              {news.slice(0, visibleNewsCount).map((item) => (
                <UpdateCard key={item.id} item={item} kind="news" onSelect={() => setSelectedNewsId(item.id)} />
              ))}
              {news.length > visibleNewsCount ? <Pressable accessibilityRole="button" onPress={() => setVisibleNewsCount((count) => count + 24)} style={styles.loadMore}><Text style={styles.tabTextActive}>More news →</Text></Pressable> : null}
            </View>
          ) : (
            <UpdateEmptyState message="No public news is available in the current snapshot." />
          )
        ) : null}

        {activeTab === "documents" ? (
          selectedDocument ? (
            <DocumentDetail document={selectedDocument} onBack={() => setSelectedDocumentId(null)} />
          ) : documents.length > 0 ? (
            <View style={styles.list}>
              {documents.slice(0, visibleDocumentCount).map((document) => (
                <DocumentCard key={document.id} document={document} onSelect={() => setSelectedDocumentId(document.id)} />
              ))}
              {documents.length > visibleDocumentCount ? <Pressable accessibilityRole="button" onPress={() => setVisibleDocumentCount((count) => count + 24)} style={styles.loadMore}><Text style={styles.tabTextActive}>More documents →</Text></Pressable> : null}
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
  safeArea: { flex: 1, backgroundColor: "#F6B59C" },
  backdrop: { position: "absolute", width: "100%", height: 230, backgroundColor: "#811E3F" },
  heroScrim: { position: "absolute", width: "100%", height: 360 },
  content: { padding: 18, paddingBottom: 30, gap: 16 },
  header: { gap: 5, minHeight: 250, justifyContent: "flex-end", paddingHorizontal: 3, paddingBottom: 10 },
  eyebrow: { color: "#B52661", fontSize: 9, fontWeight: "900", letterSpacing: 1.2 },
  title: { color: "#282A4B", fontSize: 31, lineHeight: 35, fontWeight: "900", letterSpacing: -0.7 },
  subtitle: { color: "#4D3552", fontSize: 12, lineHeight: 17 },
  tabs: { flexDirection: "row", padding: 4, borderRadius: 18, backgroundColor: "rgba(255,210,174,0.82)", borderWidth: 1, borderColor: "rgba(96,60,97,0.28)" },
  tab: { flex: 1, minHeight: 42, borderRadius: 14, alignItems: "center", justifyContent: "center" },
  tabActive: { backgroundColor: "rgba(207,51,92,0.34)" },
  tabText: { color: "#574360", fontSize: 11, fontWeight: "700" },
  tabTextActive: { color: "#B52661" },
  eventSection: { gap: 14 },
  periodTabs: { flexDirection: "row", gap: 8 },
  periodTab: { flex: 1, minHeight: 44, borderRadius: 14, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(255,214,188,0.84)", borderWidth: 1, borderColor: "rgba(96,60,97,0.28)" },
  periodTabActive: { backgroundColor: "rgba(207,51,92,0.34)" },
  emptyText: { color: "#574360", fontSize: 12, lineHeight: 18 },
  loadMore: { minHeight: 46, borderRadius: 16, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(207,51,92,0.34)" },
  eventThumb: { width: 78, height: 56, borderRadius: 12 },
  currentEvent: { height: 235, overflow: "hidden", borderRadius: 24, justifyContent: "flex-end",
    borderWidth: 1, borderColor: "rgba(255,190,236,0.60)" },
  currentEventImage: { borderRadius: 24 },
  currentEventPlain: { backgroundColor: "#B83964" },
  eventScrim: { position: "absolute", left: 0, right: 0, top: 0, bottom: 0, backgroundColor: "rgba(45, 17, 43, 0.38)" },
  currentEventCopy: { padding: 17, gap: 5 },
  currentLabel: { color: "#FFD79A", fontSize: 9, fontWeight: "900", letterSpacing: 0.8 },
  currentTitle: { color: "#FFFFFF", fontSize: 24, lineHeight: 28, fontWeight: "900" },
  currentMeta: { color: "#FFFFFF", fontSize: 11, fontWeight: "600" },
  upNextHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  sectionLabel: { color: "#B52661", fontSize: 9, fontWeight: "900", letterSpacing: 1 },
  verified: { color: "#756B70", fontSize: 7, fontWeight: "700", letterSpacing: 0.5 },
  eventList: { gap: 8 },
  eventRow: { minHeight: 72, flexDirection: "row", alignItems: "center", gap: 12, borderRadius: 18, padding: 11, backgroundColor: "rgba(255,214,188,0.84)", borderWidth: 1, borderColor: "rgba(96,60,97,0.28)" },
  dateBox: { width: 78, alignSelf: "stretch", borderRadius: 13, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(185,137,76,0.13)" },
  dateText: { color: "#B52661", fontSize: 8, lineHeight: 12, fontWeight: "900", textAlign: "center" },
  eventCopy: { flex: 1, gap: 4 },
  eventTitle: { color: "#282A4B", fontSize: 12, lineHeight: 16, fontWeight: "800" },
  eventMeta: { color: "#574360", fontSize: 9, lineHeight: 13 },
  list: { gap: 8 },
});

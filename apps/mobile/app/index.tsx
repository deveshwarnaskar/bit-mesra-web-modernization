import { LinearGradient } from "expo-linear-gradient";
import { router } from "expo-router";
import { useRef, useState } from "react";
import { Image, Pressable, ScrollView, StyleSheet, Text, View, useWindowDimensions } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import BIT_EMBLEM from "../assets/bit-emblem.png";
import HOME_PHOTO from "../assets/home/user-background-1.jpg";
import BITOTSAV from "../assets/home/story-bitotsav.jpg";
import CONVOCATION from "../assets/home/story-convocation.jpg";
import JUBILEE from "../assets/home/story-jubilee.jpg";
import RANKINGS from "../assets/home/story-rankings.jpg";

const STORIES = [
  { title: "Bitotsav 2026", detail: "The campus festival in full colour.", image: BITOTSAV, tag: "CAMPUS LIFE", wash: ["#9C1D47", "#C53A54"] as const },
  { title: "Convocation at BIT Mesra", detail: "A celebration of the next generation.", image: CONVOCATION, tag: "MILESTONES", wash: ["#A6462C", "#B75C38"] as const },
  { title: "President Murmu at BIT Mesra", detail: "The 70 Years Platinum Jubilee celebration.", image: JUBILEE, tag: "OUR LEGACY", wash: ["#6B3B7F", "#935081"] as const },
  { title: "Recognition and rankings", detail: "A look at the institute's public highlights.", image: RANKINGS, tag: "ACHIEVEMENTS", wash: ["#275D80", "#3D7898"] as const },
] as const;
const MORE = [
  { label: "Campus life", path: "/campus-life" },
  { label: "Admissions", path: "/admissions" },
  { label: "Placements", path: "/placements" },
  { label: "About BIT", path: "/about" },
] as const;

export default function HomeScreen() {
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();
  const carousel = useRef<ScrollView>(null);
  const [activeStory, setActiveStory] = useState(0);
  const [menuOpen, setMenuOpen] = useState(false);
  const storyWidth = Math.min(Math.max(width - 36, 260), 560);
  const step = storyWidth + 12;
  const showStory = (index: number) => {
    const next = Math.max(0, Math.min(STORIES.length - 1, index));
    setActiveStory(next);
    carousel.current?.scrollTo({ x: next * step, animated: true });
  };
  const goTo = (path: string) => {
    setMenuOpen(false);
    router.push(path as never);
  };

  return (
    <View style={styles.root}>
      <Image source={HOME_PHOTO} resizeMode="cover" style={styles.backdrop} />
      <LinearGradient
        colors={["rgba(255,235,220,0.12)", "rgba(255,215,196,0.03)", "rgba(230,157,143,0.68)", "#EAA7B1"]}
        locations={[0, 0.28, 0.73, 1]}
        style={StyleSheet.absoluteFill}
        pointerEvents="none"
      />
      <ScrollView
        style={styles.scroll}
        contentContainerStyle={[styles.content, { paddingTop: insets.top + 18, minHeight: Math.max(560, height - 88) }]}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.topBar}>
          <View style={styles.identity}>
            <Image source={BIT_EMBLEM} resizeMode="contain" style={styles.emblem} />
            <View>
              <Text style={styles.identityTitle}>BIT MESRA</Text>
              <Text style={styles.identityMeta}>RANCHI  /  EST. 1955</Text>
            </View>
          </View>
          <Pressable accessibilityRole="button" accessibilityLabel="Open more navigation"
            onPress={() => setMenuOpen(true)} style={styles.menuButton}>
            <Text style={styles.menuText}>☰  MORE</Text>
          </Pressable>
        </View>

        <View style={styles.spacer} />
        <View style={styles.hero}>
          <View style={styles.eyebrowRow}><View style={styles.signal} />
            <Text style={styles.eyebrow}>WELCOME TO BIT MESRA</Text></View>
          <Text accessibilityRole="header" style={[styles.title, { fontSize: Math.min(46, width * 0.109) }]}>
            Where the{"\n"}future begins.
          </Text>
          <Text style={styles.lead}>A living campus for curious minds. Explore the people and moments shaping it.</Text>
        </View>

        <View style={styles.storyHeading}>
          <View><Text style={styles.storyEyebrow}>THE CAMPUS, IN MOTION</Text>
            <Text style={styles.storyHeadingTitle}>Stories from BIT</Text></View>
          <Text style={styles.counter}>{String(activeStory + 1).padStart(2, "0")} / 0{STORIES.length}</Text>
        </View>
        <ScrollView
          ref={carousel}
          horizontal
          snapToInterval={step}
          decelerationRate="fast"
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={{ paddingHorizontal: (width - storyWidth) / 2, gap: 12 }}
          style={styles.carousel}
          onMomentumScrollEnd={(event) => {
            setActiveStory(Math.max(0, Math.min(STORIES.length - 1,
              Math.round(event.nativeEvent.contentOffset.x / step))));
          }}
        >
          {STORIES.map((story) => (
            <View key={story.title} style={[styles.storyCard, { width: storyWidth }]}>
              <Image source={story.image} resizeMode="contain"
                style={[styles.storyImage, { height: Math.round(storyWidth * 0.34) }]} />
              <LinearGradient colors={story.wash} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={styles.storyCopy}>
                <Text style={styles.storyTag}>{story.tag}</Text>
                <Text style={styles.storyTitle}>{story.title}</Text>
                <Text style={styles.storyDetail}>{story.detail}</Text>
              </LinearGradient>
            </View>
          ))}
        </ScrollView>
        <View style={styles.storyControls}>
          <Text style={styles.swipeHint}>SWIPE THE STORIES  ↔</Text>
          <View style={styles.arrowGroup}>
            <Pressable accessibilityRole="button" accessibilityLabel="Previous story"
              accessibilityState={{ disabled: activeStory === 0 }}
              onPress={() => showStory(activeStory - 1)}
              style={[styles.arrowButton, activeStory === 0 && styles.disabled]}>
              <Text style={styles.arrowText}>←</Text>
            </Pressable>
            <Pressable accessibilityRole="button" accessibilityLabel="Next story"
              accessibilityState={{ disabled: activeStory === STORIES.length - 1 }}
              onPress={() => showStory(activeStory + 1)}
              style={[styles.arrowButton, activeStory === STORIES.length - 1 && styles.disabled]}>
              <Text style={styles.arrowText}>→</Text>
            </Pressable>
          </View>
        </View>
        <Text style={styles.provenance}>UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE · IMAGERY FROM BIT MESRA'S PUBLIC HOMEPAGE{"\n"}No private student or staff systems are included. Protected and private systems remain external.</Text>
      </ScrollView>

      {menuOpen ? (
        <View style={styles.overlay}>
          <LinearGradient colors={["#FFF5EE", "#F8DFD8", "#EEDDE5"]} style={StyleSheet.absoluteFill} />
          <View style={[styles.overlayTop, { paddingTop: insets.top + 20 }]}>
            <Text style={styles.overlayEyebrow}>BIT MESRA / MORE</Text>
            <Pressable accessibilityRole="button" accessibilityLabel="Close navigation"
              onPress={() => setMenuOpen(false)} style={styles.closeButton}>
              <Text style={styles.closeText}>✕</Text>
            </Pressable>
          </View>
          <View style={styles.menuLinks}>
            {MORE.map((item, index) => (
              <Pressable key={item.path} accessibilityRole="link"
                onPress={() => goTo(item.path)} style={styles.menuLink}>
                <Text style={styles.menuNumber}>0{index + 1}</Text>
                <Text style={styles.menuLabel}>{item.label}</Text>
                <Text style={styles.menuArrow}>↗</Text>
              </Pressable>
            ))}
          </View>
          <Text style={[styles.menuFoot, { paddingBottom: insets.bottom + 32 }]}>
            HOME · BRANCHES · ERP · EVENTS · FACILITIES{"\n"}Use the dock below to move between main sections.
          </Text>
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: "#EAA7B1" },
  backdrop: { position: "absolute", width: "100%", height: "100%" },
  scroll: { flex: 1 },
  content: { flexGrow: 1, paddingBottom: 17 },
  topBar: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: 22 },
  identity: { flexDirection: "row", alignItems: "center", gap: 9 },
  emblem: { width: 40, height: 40 },
  identityTitle: { color: "#2A1E28", fontSize: 12, fontWeight: "900", letterSpacing: 1.5 },
  identityMeta: { color: "#56474C", fontSize: 8, fontWeight: "700", letterSpacing: 1, marginTop: 3 },
  menuButton: { minHeight: 42, borderRadius: 20, borderWidth: 1, borderColor: "rgba(178,129,46,0.58)",
    backgroundColor: "rgba(255,255,251,0.92)", paddingHorizontal: 13, justifyContent: "center" },
  menuText: { color: "#2A1E28", fontSize: 10, fontWeight: "900", letterSpacing: 0.7 },
  spacer: { flexGrow: 1, minHeight: 40 },
  hero: { marginHorizontal: 17, marginBottom: 23, paddingHorizontal: 19, paddingTop: 20, paddingBottom: 21, borderRadius: 23, backgroundColor: "rgba(255,253,246,0.87)", borderWidth: 1.5, borderColor: "rgba(198,155,72,0.66)", shadowColor: "#8B5670", shadowOpacity: 0.12, shadowRadius: 14, shadowOffset: { width: 0, height: 6 }, elevation: 4 },
  eyebrowRow: { flexDirection: "row", alignItems: "center", gap: 9, marginBottom: 12 },
  signal: { width: 20, height: 3, borderRadius: 2, backgroundColor: "#D2A94F" },
  eyebrow: { color: "#B52247", fontSize: 10, fontWeight: "900", letterSpacing: 1.5 },
  title: { color: "#2A1E28", lineHeight: 48, fontWeight: "900", letterSpacing: -2.2,
    textShadowColor: "rgba(255,255,255,0.50)", textShadowOffset: { width: 0, height: 3 }, textShadowRadius: 14 },
  lead: { color: "#60464E", fontSize: 13, lineHeight: 19, fontWeight: "600", maxWidth: 320, marginTop: 12 },
  storyHeading: { flexDirection: "row", alignItems: "flex-end", justifyContent: "space-between",
    paddingHorizontal: 22, marginBottom: 12, paddingTop: 14, borderTopWidth: 1, borderTopColor: "rgba(205,164,83,0.72)" },
  storyEyebrow: { color: "#A8294C", fontSize: 9, fontWeight: "900", letterSpacing: 1.3 },
  storyHeadingTitle: { color: "#2A1E28", fontSize: 20, fontWeight: "900", marginTop: 3 },
  counter: { color: "#6D3E65", fontSize: 11, fontWeight: "900", letterSpacing: 1 },
  carousel: { flexGrow: 0 },
  storyCard: { overflow: "hidden", borderRadius: 20, borderWidth: 1,
    borderColor: "rgba(192,145,58,0.66)", backgroundColor: "#FFFCF7", elevation: 3 },
  storyImage: { width: "100%", backgroundColor: "#F0E0DD" },
  storyCopy: { minHeight: 90, paddingHorizontal: 15, paddingTop: 11, paddingBottom: 14, borderTopWidth: 3, borderTopColor: "#E7B850" },
  storyTag: { color: "#FFF0D8", fontSize: 8, fontWeight: "900", letterSpacing: 1.2 },
  storyTitle: { color: "#FFFFFF", fontSize: 16, fontWeight: "900", marginTop: 2 },
  storyDetail: { color: "#FFF2E8", fontSize: 10, marginTop: 2 },
  storyControls: { flexDirection: "row", alignItems: "center", justifyContent: "space-between",
    paddingHorizontal: 22, marginTop: 9 },
  swipeHint: { color: "#765A63", fontSize: 9, fontWeight: "800", letterSpacing: 0.8 },
  arrowGroup: { flexDirection: "row", gap: 7 },
  arrowButton: { width: 42, height: 38, borderRadius: 13, borderWidth: 1,
    borderColor: "rgba(181,34,71,0.27)", backgroundColor: "#B52247",
    alignItems: "center", justifyContent: "center" },
  arrowText: { color: "#FFFFFF", fontSize: 20, lineHeight: 22 },
  disabled: { opacity: 0.4 },
  provenance: { color: "#756B70", fontSize: 7, letterSpacing: 0.5,
    lineHeight: 11, marginHorizontal: 22, marginTop: 12 },
  overlay: { position: "absolute", top: 0, bottom: 0, left: 0, right: 0,
    zIndex: 20, justifyContent: "space-between" },
  overlayTop: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: 24 },
  overlayEyebrow: { color: "#B52247", fontSize: 10, fontWeight: "900", letterSpacing: 1.3 },
  closeButton: { width: 42, height: 42, borderRadius: 21, borderWidth: 1,
    borderColor: "rgba(163,38,59,0.36)", alignItems: "center", justifyContent: "center" },
  closeText: { color: "#2A1E28", fontSize: 18 },
  menuLinks: { paddingHorizontal: 24 },
  menuLink: { minHeight: 66, flexDirection: "row", alignItems: "center", gap: 14,
    borderBottomWidth: 1, borderBottomColor: "rgba(132,119,120,0.25)" },
  menuNumber: { color: "#D29A4B", fontSize: 10, fontWeight: "900" },
  menuLabel: { flex: 1, color: "#2A1E28", fontSize: 23, fontWeight: "800" },
  menuArrow: { color: "#B52247", fontSize: 21 },
  menuFoot: { paddingHorizontal: 24, color: "#71565E", fontSize: 10, lineHeight: 17 },
});

import { LinearGradient } from "expo-linear-gradient";
import { router } from "expo-router";
import { useRef, useState } from "react";
import { Image, Pressable, ScrollView, StyleSheet, Text, View, useWindowDimensions } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import BIT_EMBLEM from "../assets/bit-emblem.png";
import CAMPUS_AERIAL from "../assets/home/campus-aerial.jpeg";
import BITOTSAV from "../assets/home/story-bitotsav.jpg";
import CONVOCATION from "../assets/home/story-convocation.jpg";
import JUBILEE from "../assets/home/story-jubilee.jpg";
import RANKINGS from "../assets/home/story-rankings.jpg";

const STORIES = [
  { title: "Bitotsav 2026", detail: "The campus festival in full colour.", image: BITOTSAV, tag: "CAMPUS LIFE" },
  { title: "Convocation at BIT Mesra", detail: "A celebration of the next generation.", image: CONVOCATION, tag: "MILESTONES" },
  { title: "President Murmu at BIT Mesra", detail: "The 70 Years Platinum Jubilee celebration.", image: JUBILEE, tag: "OUR LEGACY" },
  { title: "Recognition and rankings", detail: "A look at the institute's public highlights.", image: RANKINGS, tag: "ACHIEVEMENTS" },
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
      <Image source={CAMPUS_AERIAL} resizeMode="cover" style={styles.backdrop} />
      <LinearGradient
        colors={["rgba(3,8,29,0.62)", "rgba(7,13,43,0.37)", "rgba(7,11,36,0.88)", "#080D2B"]}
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
              <View style={styles.storyCopy}>
                <Text style={styles.storyTag}>{story.tag}</Text>
                <Text style={styles.storyTitle}>{story.title}</Text>
                <Text style={styles.storyDetail}>{story.detail}</Text>
              </View>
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
          <LinearGradient colors={["#101A44", "#17123E", "#080D2B"]} style={StyleSheet.absoluteFill} />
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
  root: { flex: 1, backgroundColor: "#080D2B" },
  backdrop: { position: "absolute", width: "100%", height: "100%" },
  scroll: { flex: 1 },
  content: { flexGrow: 1, paddingBottom: 17 },
  topBar: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: 22 },
  identity: { flexDirection: "row", alignItems: "center", gap: 9 },
  emblem: { width: 40, height: 40 },
  identityTitle: { color: "#FFFFFF", fontSize: 12, fontWeight: "900", letterSpacing: 1.5 },
  identityMeta: { color: "#D8E4FA", fontSize: 8, fontWeight: "700", letterSpacing: 1, marginTop: 3 },
  menuButton: { minHeight: 42, borderRadius: 21, borderWidth: 1, borderColor: "rgba(255,255,255,0.55)",
    backgroundColor: "rgba(9,14,45,0.60)", paddingHorizontal: 13, justifyContent: "center" },
  menuText: { color: "#FFFFFF", fontSize: 10, fontWeight: "900", letterSpacing: 0.7 },
  spacer: { flexGrow: 1, minHeight: 40 },
  hero: { paddingHorizontal: 24, paddingBottom: 27 },
  eyebrowRow: { flexDirection: "row", alignItems: "center", gap: 9, marginBottom: 12 },
  signal: { width: 20, height: 3, borderRadius: 2, backgroundColor: "#73E8FF" },
  eyebrow: { color: "#EAF9FF", fontSize: 10, fontWeight: "900", letterSpacing: 1.5 },
  title: { color: "#FFFFFF", lineHeight: 48, fontWeight: "900", letterSpacing: -2.2,
    textShadowColor: "rgba(2,5,25,0.55)", textShadowOffset: { width: 0, height: 3 }, textShadowRadius: 14 },
  lead: { color: "#E5EDFF", fontSize: 13, lineHeight: 19, fontWeight: "600", maxWidth: 320, marginTop: 12 },
  storyHeading: { flexDirection: "row", alignItems: "flex-end", justifyContent: "space-between",
    paddingHorizontal: 22, marginBottom: 12 },
  storyEyebrow: { color: "#88EDFF", fontSize: 9, fontWeight: "900", letterSpacing: 1.3 },
  storyHeadingTitle: { color: "#FFFFFF", fontSize: 20, fontWeight: "900", marginTop: 3 },
  counter: { color: "#D4E9F9", fontSize: 11, fontWeight: "900", letterSpacing: 1 },
  carousel: { flexGrow: 0 },
  storyCard: { overflow: "hidden", borderRadius: 20, borderWidth: 1,
    borderColor: "rgba(149,224,255,0.52)", backgroundColor: "rgba(9,17,48,0.90)" },
  storyImage: { width: "100%", backgroundColor: "#0B1335" },
  storyCopy: { minHeight: 83, paddingHorizontal: 14, paddingTop: 10, paddingBottom: 12 },
  storyTag: { color: "#83E9FF", fontSize: 8, fontWeight: "900", letterSpacing: 1.2 },
  storyTitle: { color: "#FFFFFF", fontSize: 16, fontWeight: "900", marginTop: 2 },
  storyDetail: { color: "#C8D5EB", fontSize: 10, marginTop: 2 },
  storyControls: { flexDirection: "row", alignItems: "center", justifyContent: "space-between",
    paddingHorizontal: 22, marginTop: 9 },
  swipeHint: { color: "#C5D8F0", fontSize: 9, fontWeight: "800", letterSpacing: 0.8 },
  arrowGroup: { flexDirection: "row", gap: 7 },
  arrowButton: { width: 42, height: 38, borderRadius: 13, borderWidth: 1,
    borderColor: "rgba(131,227,255,0.52)", backgroundColor: "rgba(15,27,60,0.82)",
    alignItems: "center", justifyContent: "center" },
  arrowText: { color: "#FFFFFF", fontSize: 20, lineHeight: 22 },
  disabled: { opacity: 0.4 },
  provenance: { color: "#9BB2D1", fontSize: 7, letterSpacing: 0.5,
    lineHeight: 11, marginHorizontal: 22, marginTop: 12 },
  overlay: { position: "absolute", top: 0, bottom: 0, left: 0, right: 0,
    zIndex: 20, justifyContent: "space-between" },
  overlayTop: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: 24 },
  overlayEyebrow: { color: "#84EAFF", fontSize: 10, fontWeight: "900", letterSpacing: 1.3 },
  closeButton: { width: 42, height: 42, borderRadius: 21, borderWidth: 1,
    borderColor: "rgba(255,255,255,0.45)", alignItems: "center", justifyContent: "center" },
  closeText: { color: "#FFFFFF", fontSize: 18 },
  menuLinks: { paddingHorizontal: 24 },
  menuLink: { minHeight: 66, flexDirection: "row", alignItems: "center", gap: 14,
    borderBottomWidth: 1, borderBottomColor: "rgba(173,217,255,0.25)" },
  menuNumber: { color: "#83E9FF", fontSize: 10, fontWeight: "900" },
  menuLabel: { flex: 1, color: "#FFFFFF", fontSize: 23, fontWeight: "800" },
  menuArrow: { color: "#BBEFFF", fontSize: 21 },
  menuFoot: { paddingHorizontal: 24, color: "#BFD3EF", fontSize: 10, lineHeight: 17 },
});

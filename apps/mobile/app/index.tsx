import { LinearGradient } from "expo-linear-gradient";
import { router } from "expo-router";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  AccessibilityInfo, Animated, Image, Pressable, ScrollView, StyleSheet,
  Text, View, useWindowDimensions,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import BIT_EMBLEM from "../assets/bit-emblem.png";
import CAMPUS_AERIAL from "../assets/home/campus-aerial.jpeg";
import CAMPUS_LIFE from "../assets/home/life-at-bit.jpg";
import EVENT_ART from "../assets/home/adrosonic.jpg";
import MDP_ART from "../assets/home/mdp.jpeg";
import INSPACE_ART from "../assets/home/inspace.jpg";
import SERVER_ART from "../assets/home/research-server-illustration.jpg";
import { openOfficialErp } from "../src/config/externalLinks";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import { CURRENT_HOME_HIGHLIGHTS, UPCOMING_EVENT_HIGHLIGHTS } from "../src/home/currentHighlights";

const PROTOTYPE_LABEL = "UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE";
const SCENE_LABELS = ["CAMPUS", "EVENTS", "RESEARCH"] as const;
const MORE_EVENTS = [
  { ...UPCOMING_EVENT_HIGHLIGHTS[1], image: MDP_ART },
  { ...UPCOMING_EVENT_HIGHLIGHTS[2], image: INSPACE_ART },
] as const;
const NAV = [
  { label: "Departments", path: "/academics", number: "01" },
  { label: "Faculty", path: "/directory", number: "02" },
  { label: "Updates", path: "/news-events", number: "03" },
  { label: "Campus life", path: "/campus-life", number: "04" },
  { label: "Research", path: "/research", number: "05" },
] as const;

export default function HomeScreen() {
  const { height, width } = useWindowDimensions();
  const insets = useSafeAreaInsets();
  const sceneHeight = Math.max(640, height - insets.bottom);
  const scroll = useRef<ScrollView>(null);
  const scrollY = useRef(new Animated.Value(0)).current;
  const slideFade = useRef(new Animated.Value(0)).current;
  const arrival = useRef(new Animated.Value(0)).current;
  const [menuOpen, setMenuOpen] = useState(false);
  const [activeScene, setActiveScene] = useState(0);
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const snapshotMetadata = repository.getSnapshotMetadata();

  useEffect(() => {
    let active = true;
    let carousel: Animated.CompositeAnimation | undefined;
    void AccessibilityInfo.isReduceMotionEnabled().then((reduceMotion) => {
      if (!active) return;
      if (reduceMotion) {
        arrival.setValue(1);
        return;
      }
      Animated.timing(arrival, { toValue: 1, duration: 900, useNativeDriver: true }).start();
      carousel = Animated.loop(Animated.sequence([
        Animated.delay(3600),
        Animated.timing(slideFade, { toValue: 1, duration: 1100, useNativeDriver: true }),
        Animated.delay(3600),
        Animated.timing(slideFade, { toValue: 0, duration: 1100, useNativeDriver: true }),
      ]));
      carousel.start();
    });
    return () => { active = false; carousel?.stop(); };
  }, [arrival, slideFade]);

  const heroDrift = scrollY.interpolate({
    inputRange: [0, sceneHeight], outputRange: [0, 92], extrapolate: "clamp",
  });
  const eventDrift = scrollY.interpolate({
    inputRange: [0, sceneHeight, sceneHeight * 2],
    outputRange: [-42, 0, 42], extrapolate: "clamp",
  });
  const researchDrift = scrollY.interpolate({
    inputRange: [sceneHeight, sceneHeight * 2, sceneHeight * 3],
    outputRange: [-42, 0, 42], extrapolate: "clamp",
  });
  const goTo = (path: string) => { setMenuOpen(false); router.push(path as never); };
  const goScene = (index: number) => {
    setActiveScene(index);
    scroll.current?.scrollTo({ y: sceneHeight * index, animated: true });
  };
  const nextScene = () => goScene(1);
  const trackScene = (offset: number) => {
    setActiveScene(Math.max(0, Math.min(2, Math.round(offset / sceneHeight))));
  };

  return (
    <View style={styles.root}>
      <Animated.ScrollView
        ref={scroll}
        showsVerticalScrollIndicator={false}
        decelerationRate="fast"
        snapToInterval={sceneHeight}
        snapToAlignment="start"
        onScrollEndDrag={(event) => trackScene(event.nativeEvent.contentOffset.y)}
        onMomentumScrollEnd={(event) => trackScene(event.nativeEvent.contentOffset.y)}
        scrollEventThrottle={16}
        onScroll={Animated.event([{ nativeEvent: { contentOffset: { y: scrollY } } }], {
          useNativeDriver: true,
        })}
      >
        <View style={[styles.scene, { height: sceneHeight }]}>
          <Animated.Image source={CAMPUS_AERIAL} resizeMode="cover"
            style={[styles.backdrop, { transform: [{ translateY: heroDrift }, { scale: 1.08 }] }]} />
          <Animated.Image source={CAMPUS_LIFE} resizeMode="cover"
            style={[styles.backdrop, { opacity: slideFade, transform: [{ translateY: heroDrift }, { scale: 1.08 }] }]} />
          <LinearGradient colors={["rgba(2,7,27,0.72)", "rgba(11,14,46,0.13)", "rgba(6,9,32,0.50)", "#080D2B"]}
            locations={[0, 0.36, 0.62, 1]} style={StyleSheet.absoluteFill} />
          <View style={styles.heroAura} pointerEvents="none" />
          <View style={[styles.topBar, { paddingTop: insets.top + 16 }]}>
            <View style={styles.identity}>
              <Image source={BIT_EMBLEM} style={styles.emblem} resizeMode="contain" />
              <View><Text style={styles.identityTitle}>BIT MESRA</Text>
                <Text style={styles.identityMeta}>RANCHI  /  EST. 1955</Text></View>
            </View>

          </View>
          <Animated.View style={[styles.heroBody, { paddingBottom: insets.bottom + 96,
            opacity: arrival, transform: [{ translateY: arrival.interpolate({ inputRange: [0, 1], outputRange: [26, 0] }) }] }]}>
            <View style={styles.indexRow}><View style={styles.signal} />
              <Text style={styles.eyebrow}>01 / 03    THE CAMPUS</Text></View>
            <Text accessibilityRole="header" style={[styles.heroTitle, { fontSize: Math.min(48, width * 0.11), lineHeight: Math.min(52, width * 0.12) }]}>Where the{ "\n" }future begins.</Text>
            <Text style={styles.heroDescription}>A living campus for curious minds. Explore what is happening now and what comes next.</Text>
            <View style={styles.heroActions}>
              <Pressable accessibilityRole="button" onPress={nextScene} style={styles.mainAction}>
                <Text style={styles.mainActionText}>ENTER THE STORY</Text><Text style={styles.actionArrow}>↓</Text>
              </Pressable>
              <Pressable accessibilityRole="button" onPress={() => goTo("/campuses")} style={styles.ghostAction}>
                <Text style={styles.ghostText}>EXPLORE CAMPUS ↗</Text>
              </Pressable>
            </View>
            <View style={styles.heroFoot}><View style={styles.slideDots}>
              <Animated.View style={[styles.activeDot, { opacity: slideFade.interpolate({ inputRange: [0, 1], outputRange: [1, 0.45] }) }]} />
              <Animated.View style={[styles.dot, { opacity: slideFade.interpolate({ inputRange: [0, 1], outputRange: [0.5, 1] }) }]} />
            </View>
              <Text style={styles.swipeCue}>SWIPE UP TO EXPLORE  ↓</Text></View>
          </Animated.View>
        </View>

        <View style={[styles.scene, { height: sceneHeight }]}>
          <Animated.Image source={EVENT_ART} resizeMode="cover" blurRadius={6}
            style={[styles.backdrop, { transform: [{ translateY: eventDrift }, { scale: 1.25 }] }]} />
          <LinearGradient colors={["#28154A", "rgba(43,21,94,0.50)", "rgba(9,9,42,0.83)", "#0B102C"]}
            locations={[0, 0.38, 0.65, 1]} style={StyleSheet.absoluteFill} />
          <View style={styles.eventAura} pointerEvents="none" />
          <View style={[styles.sceneContent, { paddingTop: insets.top + 28, paddingBottom: insets.bottom + 76 }]}>
            <View style={styles.indexRow}><View style={[styles.signal, { backgroundColor: "#FF8AB6" }]} />
              <Text style={styles.eyebrow}>02 / 03    LIVE ON CAMPUS</Text></View>
            <Text accessibilityRole="header" style={styles.sceneTitle}>The campus{ "\n" }is alive.</Text>
            <Text style={styles.sceneLead}>Ideas, people, and the next big moment.</Text>
            <View style={styles.spacer} />
            <View style={styles.eventCard}>
              <Text style={styles.cardEyebrow}>FEATURED  /  03–04 OCT 2026</Text>
              <Text style={styles.eventTitle}>{CURRENT_HOME_HIGHLIGHTS[1].title}</Text>
              <Text style={styles.eventDetail}>{CURRENT_HOME_HIGHLIGHTS[1].summary}</Text>
              <Pressable accessibilityRole="button" accessibilityLabel="See all BIT Mesra events"
                onPress={() => goTo("/news-events")} style={styles.inlineLink}>
                <Text style={styles.inlineLinkText}>DISCOVER EVENTS</Text><Text style={styles.linkArrow}>↗</Text>
              </Pressable>
            </View>
            {MORE_EVENTS.map((item) => (
              <Pressable key={item.title} accessibilityRole="button"
                accessibilityLabel={item.date + ": " + item.title}
                onPress={() => goTo("/news-events")} style={styles.nextEvent}>
                <Image source={item.image} resizeMode="cover" style={styles.nextThumb} />
                <View style={styles.nextCopy}>
                  <Text style={styles.nextDate}>{item.date}</Text>
                  <Text style={styles.nextName} numberOfLines={2}>{item.title}</Text>
                </View>
                <Text style={styles.nextArrow}>↗</Text>
              </Pressable>
            ))}
          </View>
        </View>

        <View style={[styles.scene, { height: sceneHeight }]}>
          <Animated.Image source={SERVER_ART} resizeMode="cover"
            style={[styles.backdrop, { transform: [{ translateY: researchDrift }, { scale: 1.06 }] }]} />
          <LinearGradient colors={["rgba(4,8,31,0.44)", "rgba(4,8,31,0.25)", "rgba(5,8,32,0.80)", "#05091C"]}
            locations={[0, 0.35, 0.62, 1]} style={StyleSheet.absoluteFill} />
          <View style={[styles.sceneContent, { paddingTop: insets.top + 24, paddingBottom: insets.bottom + 74 }]}>
            <View style={styles.indexRow}><View style={[styles.signal, { backgroundColor: "#68E9FF" }]} />
              <Text style={styles.eyebrow}>03 / 03    RESEARCH FRONTIER</Text></View>
            <Text accessibilityRole="header" style={styles.sceneTitle}>Built for{ "\n" }what's next.</Text>
            <Text style={styles.sceneLead}>Compute, instruments and ideas across disciplines.</Text>
            <View style={styles.spacer} />
            <View style={styles.facilityPanel}>
              <View style={styles.facilityRow}><Text style={styles.facilityIndex}>01</Text><View style={styles.facilityCopy}>
                <Text style={styles.facilityTitle}>NVIDIA-powered Centre of Excellence</Text>
                <Text style={styles.facilityDescription}>Announced with eight B200 GPU systems for AI and advanced research.</Text>
              </View></View>
              <View style={styles.divider} />
              <View style={styles.facilityRow}><Text style={styles.facilityIndex}>02</Text><View style={styles.facilityCopy}>
                <Text style={styles.facilityTitle}>Central Instrumentation Facility</Text>
                <Text style={styles.facilityDescription}>Advanced tools for material and chemical analysis.</Text>
              </View></View>
              <View style={styles.divider} />
              <View style={styles.facilityRow}><Text style={styles.facilityIndex}>03</Text><View style={styles.facilityCopy}>
                <Text style={styles.facilityTitle}>Aerospace wind tunnels</Text>
                <Text style={styles.facilityDescription}>Subsonic and supersonic testing at Space Engineering & Rocketry.</Text>
              </View></View>
              <Pressable accessibilityRole="button" onPress={() => goTo("/research")} style={styles.researchLink}>
                <Text style={styles.inlineLinkText}>EXPLORE RESEARCH</Text><Text style={styles.linkArrow}>↗</Text>
              </Pressable>
            </View>
            <Text style={styles.provenance}>CONCEPT ILLUSTRATION · NOT BIT SERVER FOOTAGE{"\n"}{PROTOTYPE_LABEL} · PUBLIC SNAPSHOT v{snapshotMetadata.snapshotVersion}{"\n"}No private student or staff systems are included. Protected and private systems remain external.</Text>
          </View>
        </View>
      </Animated.ScrollView>

      <Pressable accessibilityRole="button" accessibilityLabel="Open navigation"
        onPress={() => setMenuOpen(true)}
        style={[styles.menuButton, styles.floatingMenu, { top: insets.top + 16 }]}>
        <Text style={styles.menuGlyph}>☰</Text><Text style={styles.menuText}>MENU</Text>
      </Pressable>
      <Animated.View style={[styles.sceneDock, { bottom: insets.bottom + 10, opacity: arrival }]}>
        {SCENE_LABELS.map((label, index) => (
          <Pressable key={label} accessibilityRole="tab"
            accessibilityLabel={label + " scene, " + (index + 1) + " of 3"}
            accessibilityState={{ selected: activeScene === index }}
            onPress={() => goScene(index)}
            style={[styles.sceneTab, activeScene === index && styles.sceneTabActive]}>
            <Text style={[styles.sceneTabNumber, activeScene === index && styles.sceneTabNumberActive]}>
              {"0" + (index + 1)}
            </Text>
            <Text style={[styles.sceneTabLabel, activeScene === index && styles.sceneTabLabelActive]}>
              {label}
            </Text>
          </Pressable>
        ))}
      </Animated.View>

      {menuOpen ? <View style={styles.menuOverlay}>
        <LinearGradient colors={["#121338", "#191044", "#070C27"]} style={StyleSheet.absoluteFill} />
        <View style={[styles.menuHead, { paddingTop: insets.top + 20 }]}>
          <Text style={styles.menuOverline}>BIT MESRA / EXPLORE</Text>
          <Pressable accessibilityRole="button" accessibilityLabel="Close navigation"
            onPress={() => setMenuOpen(false)} style={styles.menuButton}><Text style={styles.closeText}>✕</Text></Pressable>
        </View>
        <View style={styles.menuLinks}>
          {NAV.map((item) => <Pressable key={item.path} accessibilityRole="button"
            onPress={() => goTo(item.path)} style={styles.menuLink}>
            <Text style={styles.menuNumber}>{item.number}</Text><Text style={styles.menuLabel}>{item.label}</Text>
            <Text style={styles.menuArrow}>↗</Text>
          </Pressable>)}
        </View>
        <Pressable accessibilityRole="link" accessibilityLabel="Open official BIT Mesra ERP portal"
          onPress={() => { setMenuOpen(false); void openOfficialErp(); }}
          style={[styles.erpLink, { marginBottom: insets.bottom + 24 }]}>
          <View><Text style={styles.erpEyebrow}>OFFICIAL PORTAL ↗</Text>
            <Text style={styles.erpTitle}>Student Login / ERP</Text></View>
          <Text style={styles.menuArrow}>↗</Text>
        </Pressable>
      </View> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: "#060A22" },
  sceneDock: { position: "absolute", left: 16, right: 16, zIndex: 9, minHeight: 56,
    flexDirection: "row", padding: 4, borderRadius: 19,
    borderWidth: 1, borderColor: "rgba(173,227,255,0.43)",
    backgroundColor: "rgba(7,13,39,0.70)", elevation: 8,
    shadowColor: "#020515", shadowOpacity: 0.30, shadowRadius: 14 },
  sceneTab: { flex: 1, minHeight: 46, borderRadius: 15,
    flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 5 },
  sceneTabActive: { backgroundColor: "rgba(123,229,255,0.20)" },
  sceneTabNumber: { color: "#A8A7CC", fontSize: 9, fontWeight: "900" },
  sceneTabNumberActive: { color: "#7DEBFF" },
  sceneTabLabel: { color: "#C7C9E3", fontSize: 9, fontWeight: "800", letterSpacing: 0.5 },
  sceneTabLabelActive: { color: "#FFFFFF" },
  scene: { overflow: "hidden", backgroundColor: "#080D2B" },
  backdrop: { position: "absolute", top: -55, left: 0, width: "100%", height: "116%" },
  heroAura: { position: "absolute", width: 290, height: 290, borderRadius: 145, right: -160, bottom: 45,
    backgroundColor: "rgba(201,54,231,0.20)" },
  eventAura: { position: "absolute", width: 290, height: 290, borderRadius: 145, left: -165, top: 165,
    backgroundColor: "rgba(241,58,143,0.22)" },
  topBar: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", paddingHorizontal: 24 },
  identity: { flexDirection: "row", alignItems: "center", gap: 10 },
  emblem: { width: 39, height: 39 },
  identityTitle: { color: "#FFFFFF", fontWeight: "900", fontSize: 12, letterSpacing: 1.6 },
  identityMeta: { color: "#DADEFF", fontWeight: "700", fontSize: 8, letterSpacing: 1.1, marginTop: 3 },
  floatingMenu: { position: "absolute", right: 24, zIndex: 10 },
  menuButton: { minWidth: 72, minHeight: 40, paddingHorizontal: 12, flexDirection: "row", alignItems: "center",
    justifyContent: "center", gap: 6, borderWidth: 1, borderColor: "rgba(255,255,255,0.5)", borderRadius: 20,
    backgroundColor: "rgba(9,12,39,0.50)" },
  menuGlyph: { color: "#FFFFFF", fontSize: 13 },
  menuText: { color: "#FFFFFF", fontSize: 9, fontWeight: "900", letterSpacing: 1 },
  heroBody: { flex: 1, justifyContent: "flex-end", paddingHorizontal: 26 },
  indexRow: { flexDirection: "row", alignItems: "center", gap: 10, marginBottom: 14 },
  signal: { width: 21, height: 3, borderRadius: 2, backgroundColor: "#65E4FF" },
  eyebrow: { color: "#F5F5FF", fontSize: 10, fontWeight: "900", letterSpacing: 1.8 },
  heroTitle: { color: "#FFFFFF", fontSize: 48, lineHeight: 51, fontWeight: "900", letterSpacing: -2.5,
    textShadowColor: "rgba(8,8,25,0.50)", textShadowOffset: { width: 0, height: 3 }, textShadowRadius: 18 },
  heroDescription: { color: "#E6E7FF", fontSize: 15, lineHeight: 22, fontWeight: "600", maxWidth: 320, marginTop: 14 },
  heroActions: { flexDirection: "row", flexWrap: "wrap", gap: 10, marginTop: 26 },
  mainAction: { minHeight: 48, paddingHorizontal: 17, borderRadius: 14, backgroundColor: "#77E9FF",
    flexDirection: "row", alignItems: "center", gap: 12 },
  mainActionText: { color: "#101735", fontSize: 10, fontWeight: "900", letterSpacing: 0.8 },
  actionArrow: { color: "#101735", fontSize: 17, fontWeight: "900" },
  ghostAction: { minHeight: 48, paddingHorizontal: 12, justifyContent: "center", borderBottomWidth: 1,
    borderBottomColor: "rgba(255,255,255,0.7)" },
  ghostText: { color: "#FFFFFF", fontSize: 10, fontWeight: "900", letterSpacing: 0.5 },
  heroFoot: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginTop: 34 },
  slideDots: { flexDirection: "row", gap: 6, alignItems: "center" },
  activeDot: { width: 21, height: 4, borderRadius: 2, backgroundColor: "#6DE7FE" },
  dot: { width: 7, height: 4, borderRadius: 2, backgroundColor: "rgba(255,255,255,0.55)" },
  swipeCue: { color: "#E0DEFF", fontSize: 9, fontWeight: "800", letterSpacing: 1 },
  sceneContent: { flex: 1, paddingHorizontal: 26 },
  sceneTitle: { color: "#FFFFFF", fontSize: 43, lineHeight: 47, fontWeight: "900", letterSpacing: -2,
    textShadowColor: "rgba(3,5,20,0.4)", textShadowOffset: { width: 0, height: 2 }, textShadowRadius: 12 },
  sceneLead: { color: "#EAE9FF", fontSize: 14, lineHeight: 20, maxWidth: 320, marginTop: 11, fontWeight: "600" },
  spacer: { flex: 1 },
  eventCard: { padding: 19, borderRadius: 21, borderWidth: 1, borderColor: "rgba(255,180,239,0.58)",
    backgroundColor: "rgba(24,17,64,0.83)" },
  cardEyebrow: { color: "#FFB6D7", fontSize: 10, letterSpacing: 1.4, fontWeight: "900" },
  eventTitle: { color: "#FFFFFF", fontSize: 29, lineHeight: 33, fontWeight: "900", marginTop: 11 },
  eventDetail: { color: "#EAE7FB", fontSize: 13, lineHeight: 18, marginTop: 6 },
  inlineLink: { alignSelf: "flex-start", flexDirection: "row", alignItems: "center", gap: 8,
    borderBottomWidth: 1, borderBottomColor: "#FF9DDD", paddingBottom: 5, marginTop: 19 },
  inlineLinkText: { color: "#FFFFFF", fontSize: 10, fontWeight: "900", letterSpacing: 1 },
  linkArrow: { color: "#8DEAFF", fontSize: 17, fontWeight: "900" },
  nextEvent: { flexDirection: "row", alignItems: "center", gap: 11, paddingVertical: 9,
    borderBottomWidth: 1, borderBottomColor: "rgba(255,255,255,0.35)" },
  nextThumb: { width: 42, height: 42, borderRadius: 9, backgroundColor: "#30265A" },
  nextCopy: { flex: 1 },
  nextDate: { color: "#FFB7D7", fontSize: 9, lineHeight: 13, fontWeight: "900" },
  nextName: { color: "#FFFFFF", fontSize: 11, lineHeight: 15, fontWeight: "800", marginTop: 2 },
  nextArrow: { color: "#FFFFFF", fontSize: 20 },
  facilityPanel: { borderRadius: 20, borderWidth: 1, borderColor: "rgba(129,226,255,0.43)",
    backgroundColor: "rgba(5,13,43,0.83)", paddingHorizontal: 17, paddingTop: 5, paddingBottom: 15 },
  facilityRow: { flexDirection: "row", gap: 12, paddingVertical: 11 },
  facilityIndex: { color: "#77E9FF", fontSize: 12, fontWeight: "900", marginTop: 2 },
  facilityCopy: { flex: 1 },
  facilityTitle: { color: "#FFFFFF", fontSize: 14, lineHeight: 18, fontWeight: "900" },
  facilityDescription: { color: "#CBDCF5", fontSize: 11, lineHeight: 15, marginTop: 3 },
  divider: { height: 1, backgroundColor: "rgba(152,207,255,0.18)" },
  researchLink: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingTop: 10 },
  provenance: { color: "#B8C5E2", fontSize: 7, lineHeight: 11, letterSpacing: 0.5, marginTop: 10 },
  menuOverlay: { position: "absolute", top: 0, bottom: 0, left: 0, right: 0, zIndex: 20, justifyContent: "space-between" },
  menuHead: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", paddingHorizontal: 26 },
  menuOverline: { color: "#75E7FF", fontSize: 10, letterSpacing: 1.5, fontWeight: "900" },
  closeText: { color: "#FFFFFF", fontSize: 18 },
  menuLinks: { paddingHorizontal: 26 },
  menuLink: { minHeight: 63, flexDirection: "row", alignItems: "center", gap: 14, borderBottomWidth: 1,
    borderBottomColor: "rgba(183,202,255,0.22)" },
  menuNumber: { color: "#73E5FF", fontSize: 10, fontWeight: "900" },
  menuLabel: { flex: 1, color: "#FFFFFF", fontSize: 24, fontWeight: "800" },
  menuArrow: { color: "#B9EAFF", fontSize: 23 },
  erpLink: { marginHorizontal: 26, padding: 18, flexDirection: "row", alignItems: "center", justifyContent: "space-between",
    borderRadius: 18, backgroundColor: "#6846E8" },
  erpEyebrow: { color: "#CAF3FF", fontSize: 9, fontWeight: "900", letterSpacing: 1 },
  erpTitle: { color: "#FFFFFF", fontSize: 18, fontWeight: "900", marginTop: 4 },
});

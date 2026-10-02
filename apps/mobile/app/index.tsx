import { useEffect, useMemo, useRef, useState } from "react";
import {
  AccessibilityInfo,
  Animated,
  ImageBackground,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { openOfficialErp } from "../src/config/externalLinks";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import {
  CURRENT_HOME_HIGHLIGHTS,
  UPCOMING_EVENT_HIGHLIGHTS,
} from "../src/home/currentHighlights";

import CAMPUS_AERIAL from "../assets/home/campus-aerial.jpeg";
const PROTOTYPE_LABEL = "UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE";

export default function HomeScreen() {
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const snapshotMetadata = repository.getSnapshotMetadata();
  const [introVisible, setIntroVisible] = useState(true);
  const [slideIndex, setSlideIndex] = useState(0);
  const introScale = useRef(new Animated.Value(1)).current;
  const introOpacity = useRef(new Animated.Value(1)).current;
  const techPulse = useRef(new Animated.Value(0)).current;
  const slideFade = useRef(new Animated.Value(1)).current;

  useEffect(() => {
    let mounted = true;
    void AccessibilityInfo.isReduceMotionEnabled().then((reduceMotion) => {
      if (!mounted || reduceMotion) {
        const timer = setTimeout(() => mounted && setIntroVisible(false), 850);
        return () => clearTimeout(timer);
      }
      Animated.parallel([
        Animated.timing(introScale, {
          toValue: 1.12,
          duration: 2800,
          useNativeDriver: true,
        }),
        Animated.sequence([
          Animated.delay(2200),
          Animated.timing(introOpacity, {
            toValue: 0,
            duration: 600,
            useNativeDriver: true,
          }),
        ]),
      ]).start(() => mounted && setIntroVisible(false));
    });
    return () => {
      mounted = false;
    };
  }, [introOpacity, introScale]);

  useEffect(() => {
    const timer = setInterval(() => {
      Animated.timing(slideFade, {
        toValue: 0,
        duration: 180,
        useNativeDriver: true,
      }).start(() => {
        setSlideIndex((current) => (current + 1) % CURRENT_HOME_HIGHLIGHTS.length);
        Animated.timing(slideFade, {
          toValue: 1,
          duration: 320,
          useNativeDriver: true,
        }).start();
      });
    }, 5600);
    return () => clearInterval(timer);
  }, [slideFade]);

  useEffect(() => {
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(techPulse, {
          toValue: 1,
          duration: 1800,
          useNativeDriver: true,
        }),
        Animated.timing(techPulse, {
          toValue: 0,
          duration: 1800,
          useNativeDriver: true,
        }),
      ]),
    );
    loop.start();
    return () => loop.stop();
  }, [techPulse]);

  const slide = CURRENT_HOME_HIGHLIGHTS[slideIndex];
  const isTech = slide.kind === "technology";

  return (
    <SafeAreaView style={styles.safeArea} edges={["top", "left", "right"]}>
      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.storyStage}>
          {isTech ? (
            <View style={styles.techBackdrop}>
              <Animated.View
                style={[
                  styles.techOrbLarge,
                  {
                    opacity: techPulse.interpolate({
                      inputRange: [0, 1],
                      outputRange: [0.28, 0.72],
                    }),
                    transform: [
                      {
                        scale: techPulse.interpolate({
                          inputRange: [0, 1],
                          outputRange: [0.9, 1.08],
                        }),
                      },
                    ],
                  },
                ]}
              />
              <View style={styles.techGridLineA} />
              <View style={styles.techGridLineB} />
              <View style={styles.techNodeRow}>
                {['B200', 'AI', 'HPC', 'VLSI'].map((node) => (
                  <View key={node} style={styles.techNode}>
                    <Text style={styles.techNodeText}>{node}</Text>
                  </View>
                ))}
              </View>
            </View>
          ) : (
            <ImageBackground
              source={slide.asset}
              resizeMode="cover"
              style={styles.storyImage}
              imageStyle={styles.storyImageStyle}
            />
          )}
          <View style={styles.storyScrim} />
          <Animated.View style={[styles.storyCopy, { opacity: slideFade }]}>
            <View style={styles.liveBadge}>
              <View style={styles.liveDot} />
              <Text style={styles.liveText}>BIT MESRA · LIVE</Text>
            </View>
            <Text style={styles.slideEyebrow}>{slide.eyebrow}</Text>
            <Text accessibilityRole="header" style={styles.slideTitle}>
              {slide.title}
            </Text>
            <Text style={styles.slideSummary} numberOfLines={3}>
              {slide.summary}
            </Text>
            <View style={styles.dots}>
              {CURRENT_HOME_HIGHLIGHTS.map((item, index) => (
                <Pressable
                  key={item.id}
                  accessibilityRole="button"
                  accessibilityLabel={"Show highlight " + String(index + 1)}
                  onPress={() => setSlideIndex(index)}
                  style={[styles.dot, index === slideIndex && styles.dotActive]}
                />
              ))}
            </View>
          </Animated.View>
        </View>

        <View style={styles.content}>
          <View style={styles.erpCard}>
            <View style={styles.erpGlow} />
            <View style={styles.erpHeader}>
              <View>
                <Text style={styles.erpEyebrow}>STUDENT ERP</Text>
                <Text accessibilityRole="header" style={styles.erpTitle}>
                  Your main student gateway
                </Text>
              </View>
              <Text style={styles.erpExternal}>↗</Text>
            </View>
            <Text style={styles.erpBody}>
              Open the official BIT Mesra ERP for student services. Sign-in stays on the official portal.
            </Text>
            <Pressable
              accessibilityRole="link"
              accessibilityLabel="Open official BIT Mesra ERP portal"
              onPress={() => void openOfficialErp()}
              style={({ pressed }) => [
                styles.erpButton,
                pressed && styles.pressed,
              ]}
            >
              <Text style={styles.erpButtonText}>OPEN OFFICIAL ERP</Text>
              <Text style={styles.erpButtonArrow}>↗</Text>
            </Pressable>
          </View>

          <View style={styles.eventsHeader}>
            <View>
              <Text style={styles.sectionEyebrow}>UPCOMING</Text>
              <Text style={styles.sectionTitle}>Events at BIT</Text>
            </View>
            <Text style={styles.swipeHint}>SWIPE →</Text>
          </View>

          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.eventRail}
          >
            {UPCOMING_EVENT_HIGHLIGHTS.map((event) => (
              <View key={event.date + "-" + event.title} style={styles.eventCard}>
                <Text style={styles.eventDate}>{event.date}</Text>
                <Text style={styles.eventTitle} numberOfLines={2}>
                  {event.title}
                </Text>
                <Text style={styles.eventMeta} numberOfLines={1}>
                  {event.meta}
                </Text>
              </View>
            ))}
          </ScrollView>

          <Text style={styles.prototypeText}>
            {PROTOTYPE_LABEL} · Public snapshot v{snapshotMetadata.snapshotVersion}. No private student or staff systems are included; protected and private systems remain external.
          </Text>
        </View>
      </ScrollView>

      {introVisible ? (
        <Animated.View style={[styles.intro, { opacity: introOpacity }]} pointerEvents="none">
          <Animated.Image
            source={CAMPUS_AERIAL}
            resizeMode="cover"
            style={[styles.introImage, { transform: [{ scale: introScale }] }]}
          />
          <View style={styles.introScrim} />
          <View style={styles.introCopy}>
            <Text style={styles.introKicker}>MESRA · RANCHI</Text>
            <Text style={styles.introTitle}>BIT Mesra</Text>
            <Text style={styles.introSubtitle}>Campus → innovation → student life</Text>
          </View>
        </Animated.View>
      ) : null}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#050A12" },
  scroll: { flex: 1, backgroundColor: "#050A12" },
  scrollContent: { paddingBottom: 18 },
  storyStage: {
    height: 338,
    marginHorizontal: 12,
    marginTop: 8,
    borderRadius: 28,
    overflow: "hidden",
    backgroundColor: "#081420",
    borderWidth: 1,
    borderColor: "rgba(93, 225, 251, 0.15)",
  },
  storyImage: { position: "absolute", left: 0, right: 0, top: 0, bottom: 0 },
  storyImageStyle: { borderRadius: 28 },
  storyScrim: {
    position: "absolute", left: 0, right: 0, top: 0, bottom: 0,
    backgroundColor: "rgba(3, 8, 15, 0.56)",
  },
  storyCopy: {
    flex: 1,
    justifyContent: "flex-end",
    padding: 22,
    gap: 8,
  },
  liveBadge: {
    alignSelf: "flex-start",
    flexDirection: "row",
    alignItems: "center",
    gap: 7,
    borderRadius: 999,
    paddingHorizontal: 10,
    paddingVertical: 6,
    backgroundColor: "rgba(2, 14, 23, 0.68)",
    borderWidth: 1,
    borderColor: "rgba(93, 225, 251, 0.22)",
  },
  liveDot: { width: 6, height: 6, borderRadius: 3, backgroundColor: "#69E8B6" },
  liveText: { color: "#9EB2C3", fontSize: 8, fontWeight: "800", letterSpacing: 0.8 },
  slideEyebrow: { color: "#5DE1FB", fontSize: 9, fontWeight: "800", letterSpacing: 1.1 },
  slideTitle: { color: "#FFFFFF", fontSize: 29, lineHeight: 33, fontWeight: "800", letterSpacing: -0.6 },
  slideSummary: { color: "#C0CED9", fontSize: 12, lineHeight: 18, maxWidth: 340 },
  dots: { flexDirection: "row", gap: 6, marginTop: 3 },
  dot: { width: 18, height: 3, borderRadius: 2, backgroundColor: "rgba(255,255,255,0.24)" },
  dotActive: { width: 34, backgroundColor: "#5DE1FB" },
  techBackdrop: { position: "absolute", left: 0, right: 0, top: 0, bottom: 0, backgroundColor: "#071523", overflow: "hidden" },
  techOrbLarge: { position: "absolute", width: 290, height: 290, borderRadius: 145, backgroundColor: "rgba(68, 225, 255, 0.19)", right: -95, top: -80, borderWidth: 1, borderColor: "rgba(112, 142, 255, 0.32)" },
  techGridLineA: { position: "absolute", height: 1, width: "130%", left: -40, top: 125, backgroundColor: "rgba(93, 225, 251, 0.18)", transform: [{ rotate: "-18deg" }] },
  techGridLineB: { position: "absolute", height: 1, width: "120%", left: -20, top: 215, backgroundColor: "rgba(112, 142, 255, 0.18)", transform: [{ rotate: "15deg" }] },
  techNodeRow: { position: "absolute", right: 22, top: 42, gap: 8 },
  techNode: { minWidth: 62, height: 30, borderRadius: 15, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(6, 21, 34, 0.76)", borderWidth: 1, borderColor: "rgba(93, 225, 251, 0.28)" },
  techNodeText: { color: "#DDF9FF", fontSize: 9, fontWeight: "800", letterSpacing: 1 },
  content: { paddingHorizontal: 16, paddingTop: 14, gap: 16 },
  erpCard: { borderRadius: 24, padding: 18, backgroundColor: "#0C1C2B", borderWidth: 1, borderColor: "rgba(80, 221, 251, 0.31)", overflow: "hidden", gap: 9 },
  erpGlow: { position: "absolute", width: 180, height: 180, borderRadius: 90, backgroundColor: "rgba(80, 221, 251, 0.08)", right: -80, top: -85 },
  erpHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start" },
  erpEyebrow: { color: "#50DDFB", fontSize: 9, fontWeight: "900", letterSpacing: 1.2 },
  erpTitle: { marginTop: 4, color: "#FFFFFF", fontSize: 20, lineHeight: 25, fontWeight: "800" },
  erpExternal: { color: "#50DDFB", fontSize: 24, fontWeight: "800" },
  erpBody: { color: "#9CAFBE", fontSize: 11, lineHeight: 16, maxWidth: 315 },
  erpButton: { marginTop: 2, minHeight: 48, borderRadius: 24, backgroundColor: "#50DDFB", alignSelf: "flex-start", flexDirection: "row", alignItems: "center", gap: 9, paddingHorizontal: 18 },
  erpButtonText: { color: "#04131B", fontSize: 10, fontWeight: "900", letterSpacing: 0.6 },
  erpButtonArrow: { color: "#04131B", fontSize: 16, fontWeight: "900" },
  eventsHeader: { flexDirection: "row", alignItems: "flex-end", justifyContent: "space-between", paddingTop: 2 },
  sectionEyebrow: { color: "#5DE1FB", fontSize: 9, fontWeight: "800", letterSpacing: 1.1 },
  sectionTitle: { marginTop: 3, color: "#FFFFFF", fontSize: 20, lineHeight: 24, fontWeight: "800" },
  swipeHint: { color: "#7E93A6", fontSize: 8, fontWeight: "800", letterSpacing: 0.8 },
  eventRail: { gap: 10, paddingRight: 16 },
  eventCard: { width: 210, minHeight: 108, borderRadius: 20, padding: 14, backgroundColor: "#0C1723", borderWidth: 1, borderColor: "rgba(133, 155, 176, 0.18)", justifyContent: "space-between" },
  eventDate: { color: "#54DFFB", fontSize: 8, fontWeight: "900", letterSpacing: 0.8 },
  eventTitle: { color: "#F5F8FB", fontSize: 14, lineHeight: 18, fontWeight: "700" },
  eventMeta: { color: "#8498AA", fontSize: 10, lineHeight: 13 },
  prototypeText: { color: "#6E8294", fontSize: 9, lineHeight: 13, paddingBottom: 2 },
  pressed: { opacity: 0.72, transform: [{ scale: 0.985 }] },
  intro: { position: "absolute", left: 0, right: 0, top: 0, bottom: 0, backgroundColor: "#03070D", zIndex: 50, overflow: "hidden" },
  introImage: { position: "absolute", left: 0, right: 0, top: 0, bottom: 0, width: "100%", height: "100%" },
  introScrim: { position: "absolute", left: 0, right: 0, top: 0, bottom: 0, backgroundColor: "rgba(1, 5, 10, 0.43)" },
  introCopy: { position: "absolute", left: 24, right: 24, bottom: 118, gap: 5 },
  introKicker: { color: "#5DE1FB", fontSize: 10, fontWeight: "900", letterSpacing: 1.5 },
  introTitle: { color: "#FFFFFF", fontSize: 44, lineHeight: 48, fontWeight: "900", letterSpacing: -1.4 },
  introSubtitle: { color: "#C0CED9", fontSize: 13, fontWeight: "600" },
});

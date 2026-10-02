import { router } from "expo-router";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  AccessibilityInfo,
  Animated,
  Image,
  ImageBackground,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import BIT_EMBLEM from "../assets/bit-emblem.png";
import CAMPUS_AERIAL from "../assets/home/campus-aerial.jpeg";
import { openOfficialErp } from "../src/config/externalLinks";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import { CURRENT_HOME_HIGHLIGHTS } from "../src/home/currentHighlights";

const PROTOTYPE_LABEL = "UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE";
const TECH_SPOTLIGHT = CURRENT_HOME_HIGHLIGHTS[0];
const FEATURED_EVENT = CURRENT_HOME_HIGHLIGHTS[1];

export default function HomeScreen() {
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const snapshotMetadata = repository.getSnapshotMetadata();
  const [introVisible, setIntroVisible] = useState(true);
  const introScale = useRef(new Animated.Value(1)).current;
  const introOpacity = useRef(new Animated.Value(1)).current;

  useEffect(() => {
    let mounted = true;

    void AccessibilityInfo.isReduceMotionEnabled().then((reduceMotion) => {
      if (!mounted || reduceMotion) {
        setIntroVisible(false);
        return;
      }

      Animated.parallel([
        Animated.timing(introScale, {
          toValue: 1.1,
          duration: 2400,
          useNativeDriver: true,
        }),
        Animated.sequence([
          Animated.delay(1850),
          Animated.timing(introOpacity, {
            toValue: 0,
            duration: 550,
            useNativeDriver: true,
          }),
        ]),
      ]).start(() => mounted && setIntroVisible(false));
    });

    return () => {
      mounted = false;
    };
  }, [introOpacity, introScale]);

  return (
    <SafeAreaView style={styles.safeArea} edges={["top", "left", "right"]}>
      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <ImageBackground
          source={CAMPUS_AERIAL}
          resizeMode="cover"
          style={styles.hero}
          imageStyle={styles.heroImage}
        >
          <View style={styles.heroScrim} />
          <View style={styles.heroTopRow}>
            <View style={styles.brandPill}>
              <View style={styles.brandMark}>
                <Image source={BIT_EMBLEM} resizeMode="contain" style={styles.brandLogo} />
              </View>
              <View>
                <Text style={styles.brandName}>BIT MESRA</Text>
                <Text style={styles.brandMeta}>RANCHI · EST. 1955</Text>
              </View>
            </View>

            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Open BIT Mesra events"
              onPress={() => router.push("/news-events")}
              style={({ pressed }) => [
                styles.eventsShortcut,
                pressed && styles.pressed,
              ]}
            >
              <Text style={styles.eventsShortcutText}>EVENTS</Text>
              <Text style={styles.eventsShortcutArrow}>↗</Text>
            </Pressable>
          </View>

          <View style={styles.heroCopy}>
            <Text style={styles.heroEyebrow}>MESRA · RANCHI</Text>
            <Text accessibilityRole="header" style={styles.heroTitle}>
              BIT Mesra
            </Text>
            <Text style={styles.heroSubtitle}>
              Engineering, research and campus life in one place.
            </Text>
          </View>
        </ImageBackground>

        <View style={styles.content}>
          <View style={styles.erpCard}>
            <View style={styles.erpAccent} />
            <View style={styles.erpHeader}>
              <View style={styles.erpCopy}>
                <Text style={styles.erpEyebrow}>STUDENT LOGIN / ERP</Text>
                <Text accessibilityRole="header" style={styles.erpTitle}>
                  Your student gateway
                </Text>
                <Text style={styles.erpBody}>
                  Open BIT Mesra&apos;s official ERP securely in your browser.
                  Sign-in stays on the official portal.
                </Text>
              </View>
              <Text style={styles.erpExternal}>↗</Text>
            </View>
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

          <View style={styles.sectionHeader}>
            <View>
              <Text style={styles.sectionEyebrow}>HAPPENING AT BIT</Text>
              <Text style={styles.sectionTitle}>Featured event</Text>
            </View>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="See all BIT Mesra events"
              onPress={() => router.push("/news-events")}
              style={({ pressed }) => pressed && styles.pressed}
            >
              <Text style={styles.sectionAction}>See all →</Text>
            </Pressable>
          </View>

          <Pressable
            accessibilityRole="button"
            accessibilityLabel={"Open event " + FEATURED_EVENT.title}
            onPress={() => router.push("/news-events")}
            style={({ pressed }) => [
              styles.featuredEventShell,
              pressed && styles.featuredEventPressed,
            ]}
          >
            <ImageBackground
              source={FEATURED_EVENT.asset}
              resizeMode="cover"
              style={styles.featuredEventImage}
              imageStyle={styles.featuredEventImageRadius}
            >
              <View style={styles.eventScrim} />
              <View style={styles.eventDatePill}>
                <Text style={styles.eventDateText}>03–04 OCT</Text>
              </View>
              <View style={styles.eventCopy}>
                <Text style={styles.eventLabel}>CURRENT EVENT</Text>
                <Text style={styles.eventTitle}>{FEATURED_EVENT.title}</Text>
                <Text style={styles.eventSummary}>{FEATURED_EVENT.summary}</Text>
                <Text style={styles.eventCta}>VIEW EVENT →</Text>
              </View>
            </ImageBackground>
          </Pressable>

          <View style={styles.spotlight}>
            <View style={styles.spotlightMark}>
              <Text style={styles.spotlightMarkText}>AI</Text>
            </View>
            <View style={styles.spotlightCopy}>
              <Text style={styles.spotlightEyebrow}>INSTITUTE SPOTLIGHT</Text>
              <Text style={styles.spotlightTitle}>{TECH_SPOTLIGHT.title}</Text>
              <Text style={styles.spotlightBody} numberOfLines={2}>
                {TECH_SPOTLIGHT.summary}
              </Text>
            </View>
          </View>

          <Text style={styles.prototypeText}>
            {PROTOTYPE_LABEL} · Public snapshot v
            {snapshotMetadata.snapshotVersion}. No private student or staff systems are included. Protected and private systems remain external.
          </Text>
        </View>
      </ScrollView>

      {introVisible ? (
        <Animated.View
          style={[styles.intro, { opacity: introOpacity }]}
          pointerEvents="none"
        >
          <Animated.Image
            source={CAMPUS_AERIAL}
            resizeMode="cover"
            style={[styles.introImage, { transform: [{ scale: introScale }] }]}
          />
          <View style={styles.introScrim} />
          <View style={styles.introCopy}>
            <Text style={styles.introKicker}>MESRA · RANCHI</Text>
            <Text style={styles.introTitle}>BIT Mesra</Text>
            <Text style={styles.introSubtitle}>
              Campus · innovation · student life
            </Text>
          </View>
        </Animated.View>
      ) : null}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F6F1E8" },
  scroll: { flex: 1, backgroundColor: "#F6F1E8" },
  scrollContent: { paddingBottom: 22 },
  hero: {
    height: 306,
    marginHorizontal: 12,
    marginTop: 8,
    overflow: "hidden",
    borderRadius: 28,
    justifyContent: "space-between",
  },
  heroImage: { borderRadius: 28 },
  heroScrim: {
    position: "absolute", left: 0, right: 0, top: 0, bottom: 0,
    backgroundColor: "rgba(36, 18, 22, 0.34)",
  },
  heroTopRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    padding: 16,
  },
  brandPill: {
    flexDirection: "row",
    alignItems: "center",
    gap: 9,
    paddingHorizontal: 9,
    paddingVertical: 7,
    borderRadius: 18,
    backgroundColor: "rgba(255, 253, 249, 0.92)",
  },
  brandMark: {
    width: 36,
    height: 36,
    borderRadius: 18,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#FFFDF9",
    overflow: "hidden",
  },
  brandLogo: { width: 32, height: 32 },
  brandName: {
    color: "#17212B",
    fontSize: 10,
    fontWeight: "900",
    letterSpacing: 0.9,
  },
  brandMeta: {
    marginTop: 1,
    color: "#6B625B",
    fontSize: 7,
    fontWeight: "700",
    letterSpacing: 0.5,
  },
  eventsShortcut: {
    minHeight: 38,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 13,
    borderRadius: 19,
    backgroundColor: "rgba(255, 253, 249, 0.94)",
  },
  eventsShortcutText: {
    color: "#7A2635",
    fontSize: 9,
    fontWeight: "900",
    letterSpacing: 0.8,
  },
  eventsShortcutArrow: {
    color: "#7A2635",
    fontSize: 14,
    fontWeight: "900",
  },
  heroCopy: {
    paddingHorizontal: 20,
    paddingBottom: 22,
    gap: 3,
  },
  heroEyebrow: {
    color: "#F5E7D2",
    fontSize: 9,
    fontWeight: "900",
    letterSpacing: 1.4,
  },
  heroTitle: {
    color: "#FFFFFF",
    fontSize: 40,
    lineHeight: 44,
    fontWeight: "900",
    letterSpacing: -1.1,
  },
  heroSubtitle: {
    color: "#F8F1E8",
    fontSize: 12,
    lineHeight: 17,
    fontWeight: "600",
  },
  content: {
    paddingHorizontal: 18,
    paddingTop: 16,
    gap: 16,
  },
  erpCard: {
    overflow: "hidden",
    borderRadius: 24,
    padding: 18,
    paddingLeft: 24,
    gap: 12,
    backgroundColor: "#FFFDF9",
    borderWidth: 1,
    borderColor: "#D9CDBD",
  },
  erpAccent: {
    position: "absolute",
    left: 0,
    top: 0,
    bottom: 0,
    width: 7,
    backgroundColor: "#7A2635",
  },
  erpHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    gap: 10,
  },
  erpCopy: { flex: 1, gap: 5 },
  erpEyebrow: {
    color: "#7A2635",
    fontSize: 9,
    fontWeight: "900",
    letterSpacing: 1,
  },
  erpTitle: {
    color: "#17212B",
    fontSize: 21,
    lineHeight: 25,
    fontWeight: "900",
  },
  erpBody: {
    color: "#5B6670",
    fontSize: 11,
    lineHeight: 16,
    maxWidth: 285,
  },
  erpExternal: {
    color: "#7A2635",
    fontSize: 23,
    fontWeight: "900",
  },
  erpButton: {
    alignSelf: "flex-start",
    minHeight: 46,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingHorizontal: 17,
    borderRadius: 23,
    backgroundColor: "#7A2635",
  },
  erpButtonText: {
    color: "#FFFFFF",
    fontSize: 9,
    fontWeight: "900",
    letterSpacing: 0.6,
  },
  erpButtonArrow: {
    color: "#FFFFFF",
    fontSize: 15,
    fontWeight: "900",
  },
  sectionHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-end",
    marginTop: 2,
  },
  sectionEyebrow: {
    color: "#7A2635",
    fontSize: 9,
    fontWeight: "900",
    letterSpacing: 1,
  },
  sectionTitle: {
    marginTop: 3,
    color: "#17212B",
    fontSize: 25,
    lineHeight: 29,
    fontWeight: "900",
  },
  sectionAction: {
    color: "#7A2635",
    fontSize: 10,
    fontWeight: "900",
    paddingVertical: 5,
  },
  featuredEventShell: {
    overflow: "hidden",
    minHeight: 222,
    borderRadius: 24,
    borderWidth: 1,
    borderColor: "#D9CDBD",
    backgroundColor: "#E9DED0",
  },
  featuredEventPressed: { opacity: 0.88, transform: [{ scale: 0.992 }] },
  featuredEventImage: {
    minHeight: 222,
    justifyContent: "space-between",
    padding: 16,
  },
  featuredEventImageRadius: { borderRadius: 24 },
  eventScrim: {
    position: "absolute", left: 0, right: 0, top: 0, bottom: 0,
    backgroundColor: "rgba(40, 15, 22, 0.45)",
  },
  eventDatePill: {
    alignSelf: "flex-start",
    paddingHorizontal: 10,
    paddingVertical: 7,
    borderRadius: 16,
    backgroundColor: "rgba(255, 253, 249, 0.94)",
  },
  eventDateText: {
    color: "#7A2635",
    fontSize: 9,
    fontWeight: "900",
    letterSpacing: 0.6,
  },
  eventCopy: { gap: 5 },
  eventLabel: {
    color: "#F2DDBD",
    fontSize: 8,
    fontWeight: "900",
    letterSpacing: 1,
  },
  eventTitle: {
    color: "#FFFFFF",
    fontSize: 25,
    lineHeight: 29,
    fontWeight: "900",
  },
  eventSummary: {
    color: "#F7EFE8",
    fontSize: 11,
    lineHeight: 16,
    fontWeight: "600",
  },
  eventCta: {
    marginTop: 4,
    color: "#FFFFFF",
    fontSize: 9,
    fontWeight: "900",
    letterSpacing: 0.7,
  },
  spotlight: {
    flexDirection: "row",
    gap: 13,
    padding: 15,
    borderRadius: 20,
    backgroundColor: "#7A2635",
  },
  spotlightMark: {
    width: 44,
    height: 44,
    borderRadius: 22,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#B98A44",
  },
  spotlightMarkText: {
    color: "#5E1826",
    fontSize: 12,
    fontWeight: "900",
  },
  spotlightCopy: { flex: 1, gap: 3 },
  spotlightEyebrow: {
    color: "#F2DDBD",
    fontSize: 8,
    fontWeight: "900",
    letterSpacing: 0.8,
  },
  spotlightTitle: {
    color: "#FFFFFF",
    fontSize: 13,
    lineHeight: 17,
    fontWeight: "900",
  },
  spotlightBody: {
    color: "#E7D7D1",
    fontSize: 9,
    lineHeight: 13,
  },
  prototypeText: {
    color: "#746C65",
    fontSize: 8,
    lineHeight: 12,
    paddingBottom: 2,
  },
  pressed: { opacity: 0.72, transform: [{ scale: 0.985 }] },
  intro: {
    position: "absolute", left: 0, right: 0, top: 0, bottom: 0,
    zIndex: 50,
    overflow: "hidden",
    backgroundColor: "#2F171D",
  },
  introImage: {
    position: "absolute",
    left: 0,
    right: 0,
    top: 0,
    bottom: 0,
    width: "100%",
    height: "100%",
  },
  introScrim: {
    position: "absolute", left: 0, right: 0, top: 0, bottom: 0,
    backgroundColor: "rgba(36, 16, 21, 0.4)",
  },
  introCopy: {
    position: "absolute",
    left: 24,
    right: 24,
    bottom: 118,
    gap: 4,
  },
  introKicker: {
    color: "#F2DDBD",
    fontSize: 10,
    fontWeight: "900",
    letterSpacing: 1.5,
  },
  introTitle: {
    color: "#FFFFFF",
    fontSize: 44,
    lineHeight: 48,
    fontWeight: "900",
    letterSpacing: -1.4,
  },
  introSubtitle: {
    color: "#F5ECE5",
    fontSize: 13,
    fontWeight: "700",
  },
});

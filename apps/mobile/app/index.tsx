import { type Href, Link } from "expo-router";
import { ScrollView, StyleSheet, Text, View, Pressable } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import { CinematicHero } from "../src/home/CinematicHero";
import { createHomeViewModel } from "../src/home/homeModel";
import { StoryRail } from "../src/home/StoryRail";
import { TrustStrip } from "../src/home/TrustStrip";
import { theme } from "../src/theme";

const PROTOTYPE_LABEL = "UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE";

const LAUNCH_ITEMS = [
  { label: "Admissions", path: "/admissions", mark: "A" },
  { label: "Research", path: "/research", mark: "R" },
  { label: "Campus", path: "/campuses", mark: "C" },
  { label: "Directory", path: "/directory", mark: "D" },
] as const;

export default function HomeScreen() {
  const repository = createDefaultContentRepository();
  const viewModel = createHomeViewModel(repository);

  return (
    <SafeAreaView style={styles.safeArea} edges={["top", "left", "right"]}>
      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <CinematicHero prototypeLabel={PROTOTYPE_LABEL} />

        <View style={styles.dashboard}>
          <StoryRail />

          <View style={styles.section}>
            <View style={styles.sectionHeader}>
              <View>
                <Text style={styles.eyebrow}>NOW AT BIT</Text>
                <Text accessibilityRole="header" style={styles.sectionTitle}>
                  What matters today
                </Text>
              </View>
              <Link href={"/news-events" as Href} asChild>
                <Pressable accessibilityRole="link" style={styles.textAction}>
                  <Text style={styles.textActionLabel}>All updates ↗</Text>
                </Pressable>
              </Link>
            </View>

            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              contentContainerStyle={styles.pulseRail}
            >
              {viewModel.latestNotice ? (
                <Link href={"/notices" as Href} asChild>
                  <Pressable
                    accessibilityRole="link"
                    accessibilityLabel={"Notice: " + viewModel.latestNotice.title}
                    style={({ pressed }) => [
                      styles.pulseCard,
                      pressed && styles.pressed,
                    ]}
                  >
                    <Text style={styles.pulseType}>NOTICE</Text>
                    <Text style={styles.pulseTitle} numberOfLines={3}>
                      {viewModel.latestNotice.title}
                    </Text>
                    <Text style={styles.pulseMeta}>
                      {viewModel.latestNotice.noticeNumber ||
                        viewModel.latestNotice.sourceDateLabel ||
                        "Public announcement"}
                    </Text>
                  </Pressable>
                </Link>
              ) : null}

              {viewModel.featuredNews ? (
                <Link href={"/news-events" as Href} asChild>
                  <Pressable
                    accessibilityRole="link"
                    accessibilityLabel={"News: " + viewModel.featuredNews.title}
                    style={({ pressed }) => [
                      styles.pulseCard,
                      styles.pulseCardAccent,
                      pressed && styles.pressed,
                    ]}
                  >
                    <Text style={styles.pulseType}>NEWS</Text>
                    <Text style={styles.pulseTitle} numberOfLines={3}>
                      {viewModel.featuredNews.title}
                    </Text>
                    <Text style={styles.pulseMeta}>Campus update</Text>
                  </Pressable>
                </Link>
              ) : null}

              {viewModel.featuredAchievement ? (
                <Link href={"/research" as Href} asChild>
                  <Pressable
                    accessibilityRole="link"
                    accessibilityLabel={"Research: " + viewModel.featuredAchievement.title}
                    style={({ pressed }) => [
                      styles.pulseCard,
                      styles.pulseCardWarm,
                      pressed && styles.pressed,
                    ]}
                  >
                    <Text style={styles.pulseType}>RESEARCH</Text>
                    <Text style={styles.pulseTitle} numberOfLines={3}>
                      {viewModel.featuredAchievement.title}
                    </Text>
                    <Text style={styles.pulseMeta}>Impact & innovation</Text>
                  </Pressable>
                </Link>
              ) : null}
            </ScrollView>
          </View>

          <View style={styles.techCard}>
            <View style={styles.techGlow} />
            <View style={styles.techTop}>
              <Text style={styles.eyebrow}>FUTURE STACK</Text>
              <Text style={styles.techSignal}>● LIVE CONCEPT</Text>
            </View>
            <Text style={styles.techTitle}>AI · HPC · GPU · Research</Text>
            <Text style={styles.techCopy}>
              A compact motion-led technology story will live here — not a fake
              server-room slideshow.
            </Text>
            <View style={styles.techNodes}>
              {["AI", "GPU", "HPC", "DATA"].map((node) => (
                <View key={node} style={styles.techNode}>
                  <Text style={styles.techNodeText}>{node}</Text>
                </View>
              ))}
            </View>
          </View>

          <View style={styles.section}>
            <Text style={styles.eyebrow}>LAUNCHPAD</Text>
            <View style={styles.launchGrid}>
              {LAUNCH_ITEMS.map((item) => (
                <Link key={item.path} href={item.path as Href} asChild>
                  <Pressable
                    accessibilityRole="link"
                    accessibilityLabel={item.label}
                    style={({ pressed }) => [
                      styles.launchTile,
                      pressed && styles.pressed,
                    ]}
                  >
                    <Text style={styles.launchMark}>{item.mark}</Text>
                    <Text style={styles.launchLabel}>{item.label}</Text>
                    <Text style={styles.launchArrow}>↗</Text>
                  </Pressable>
                </Link>
              ))}
            </View>
          </View>

          <TrustStrip
            schemaVersion={viewModel.schemaVersion}
            snapshotVersion={viewModel.snapshotVersion}
            generatedAt={viewModel.snapshotGeneratedAt}
          />

          <Text style={styles.boundaryText}>
            No private student or staff systems are included; protected and private systems remain external.
          </Text>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: theme.home.canvas,
  },
  scroll: {
    flex: 1,
    backgroundColor: theme.home.canvas,
  },
  scrollContent: {
    paddingBottom: 22,
  },
  dashboard: {
    paddingHorizontal: 18,
    paddingTop: 20,
    gap: 26,
  },
  section: {
    gap: 12,
  },
  sectionHeader: {
    flexDirection: "row",
    alignItems: "flex-end",
    justifyContent: "space-between",
    gap: 12,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.home.cyan,
    fontSize: 9,
    lineHeight: 12,
  },
  sectionTitle: {
    ...theme.typography.title,
    color: theme.home.text,
    fontSize: 23,
    lineHeight: 28,
  },
  textAction: {
    minHeight: 40,
    justifyContent: "center",
  },
  textActionLabel: {
    color: theme.home.textMuted,
    fontSize: 12,
    fontWeight: "700",
  },
  pulseRail: {
    gap: 10,
    paddingRight: 18,
  },
  pulseCard: {
    width: 230,
    minHeight: 138,
    borderRadius: 22,
    padding: 15,
    justifyContent: "space-between",
    backgroundColor: theme.home.panel,
    borderWidth: 1,
    borderColor: theme.home.hairline,
  },
  pulseCardAccent: {
    backgroundColor: "rgba(91, 124, 255, 0.12)",
    borderColor: "rgba(91, 124, 255, 0.28)",
  },
  pulseCardWarm: {
    backgroundColor: "rgba(255, 179, 106, 0.09)",
    borderColor: "rgba(255, 179, 106, 0.24)",
  },
  pulseType: {
    ...theme.typography.eyebrow,
    color: theme.home.textMuted,
    fontSize: 8,
  },
  pulseTitle: {
    ...theme.typography.cardTitle,
    color: theme.home.text,
    fontSize: 16,
    lineHeight: 20,
  },
  pulseMeta: {
    ...theme.typography.caption,
    color: theme.home.textMuted,
    fontSize: 11,
  },
  techCard: {
    minHeight: 190,
    overflow: "hidden",
    borderRadius: 24,
    padding: 18,
    gap: 9,
    backgroundColor: "#0b1530",
    borderWidth: 1,
    borderColor: "rgba(56, 215, 255, 0.24)",
  },
  techGlow: {
    position: "absolute",
    width: 190,
    height: 190,
    borderRadius: 95,
    backgroundColor: "rgba(56, 215, 255, 0.10)",
    right: -65,
    top: -85,
  },
  techTop: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  techSignal: {
    color: theme.home.success,
    fontSize: 8,
    fontWeight: "800",
    letterSpacing: 0.8,
  },
  techTitle: {
    color: theme.home.text,
    fontSize: 23,
    lineHeight: 27,
    fontWeight: "800",
    letterSpacing: -0.4,
  },
  techCopy: {
    color: theme.home.textMuted,
    fontSize: 12,
    lineHeight: 17,
    maxWidth: 330,
  },
  techNodes: {
    flexDirection: "row",
    gap: 8,
    marginTop: 4,
  },
  techNode: {
    minWidth: 48,
    height: 28,
    paddingHorizontal: 10,
    borderRadius: 14,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "rgba(255,255,255,0.05)",
    borderWidth: 1,
    borderColor: theme.home.hairline,
  },
  techNodeText: {
    color: theme.home.cyan,
    fontSize: 9,
    fontWeight: "800",
    letterSpacing: 0.8,
  },
  launchGrid: {
    flexDirection: "row",
    gap: 9,
  },
  launchTile: {
    flex: 1,
    minHeight: 92,
    borderRadius: 19,
    padding: 11,
    backgroundColor: theme.home.panel,
    borderWidth: 1,
    borderColor: theme.home.hairline,
    justifyContent: "space-between",
  },
  launchMark: {
    color: theme.home.cyan,
    fontSize: 11,
    fontWeight: "900",
  },
  launchLabel: {
    color: theme.home.text,
    fontSize: 11,
    fontWeight: "700",
  },
  launchArrow: {
    position: "absolute",
    right: 9,
    top: 7,
    color: theme.home.textMuted,
    fontSize: 12,
  },
  boundaryText: {
    color: theme.home.textMuted,
    fontSize: 10,
    lineHeight: 14,
    paddingBottom: 8,
  },
  pressed: {
    opacity: 0.72,
    transform: [{ scale: 0.985 }],
  },
});

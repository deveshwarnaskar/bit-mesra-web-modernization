import { router } from "expo-router";
import { LinearGradient } from "expo-linear-gradient";
import { useCallback, useMemo, useState } from "react";
import {
  ActivityIndicator,
  Image,
  InteractionManager,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import SERVER_ART from "../assets/home/user-background-3.jpg";
import {
  createDefaultContentRepository,
  getBundledProjectionManifest,
} from "../src/content/realSnapshotRepository";

const FACILITIES = [
  {
    number: "01",
    title: "NVIDIA-powered Centre of Excellence",
    detail:
      "Announced with eight B200 GPU systems for AI, robotics, data science and interdisciplinary research.",
  },
  {
    number: "02",
    title: "Central Instrumentation Facility",
    detail:
      "Shared instrumentation supports material, chemical and physical characterization.",
  },
  {
    number: "03",
    title: "Aerospace wind tunnels",
    detail:
      "Space Engineering & Rocketry hosts subsonic and supersonic test facilities.",
  },
] as const;

const RESEARCH_PAGE_SIZE = 6;

type ArchiveKind = "achievements" | "publications";

type ArchivePreviewItem = {
  readonly id: string;
  readonly title: string;
  readonly meta?: string;
  readonly summary?: string;
};

export default function ResearchScreen() {
  const manifest = useMemo(() => getBundledProjectionManifest(), []);
  const [archiveKind, setArchiveKind] = useState<ArchiveKind | null>(null);
  const [previewItems, setPreviewItems] = useState<readonly ArchivePreviewItem[]>([]);
  const [loadingArchive, setLoadingArchive] = useState(false);
  const [visibleCount, setVisibleCount] = useState(RESEARCH_PAGE_SIZE);

  const loadArchivePreview = useCallback((kind: ArchiveKind) => {
    setArchiveKind(kind);
    setPreviewItems([]);
    setVisibleCount(RESEARCH_PAGE_SIZE);
    setLoadingArchive(true);

    InteractionManager.runAfterInteractions(() => {
      const repository = createDefaultContentRepository();

      if (kind === "achievements") {
        const items = repository
          .list("achievements")
          .map((item) => ({
            id: item.id,
            title: item.title,
            meta: item.sourceDateLabel,
            summary: item.summary,
          }));
        setPreviewItems(items);
      } else {
        const items = repository
          .list("publications")
          .map((item) => ({
            id: item.id,
            title: item.title,
            meta: [item.yearLabel, item.categoryLabel].filter(Boolean).join(" · "),
            summary: item.citationText || item.summary,
          }));
        setPreviewItems(items);
      }

      setLoadingArchive(false);
    });
  }, []);

  const selectedTotal =
    archiveKind === "achievements"
      ? manifest.collectionCounts.achievements
      : archiveKind === "publications"
        ? manifest.collectionCounts.publications
        : 0;

  return (
    <SafeAreaView style={styles.screen} edges={["top", "left", "right"]}>
      <LinearGradient colors={["#D5DDDE","#A9D5CB","#5ABCAF","#A9D5C4"]} style={StyleSheet.absoluteFill} />
      <Image source={SERVER_ART} resizeMode="contain" style={styles.backdrop} />
      <LinearGradient
        colors={["rgba(213,221,222,0.00)", "rgba(169,213,203,0.05)", "#5ABCAF"]}
        style={styles.photoScrim}
        pointerEvents="none"
      />

      <ScrollView
        contentContainerStyle={styles.container}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.hero}>
          <View style={styles.heroCopy}>
            <Text style={styles.eyebrow}>03 / FACILITIES & RESEARCH</Text>
            <Text accessibilityRole="header" style={styles.title}>
              Built for{"\n"}what&apos;s next.
            </Text>
            <Text style={styles.lead}>
              Compute, instruments and ideas across disciplines.
            </Text>
          </View>
        </View>

        <Text style={styles.illustrationNote}>ILLUSTRATIVE SERVER-ROOM IMAGE · NOT BIT MESRA FACILITY FOOTAGE</Text>

        <View style={styles.facilityPanel}>
          <Text style={styles.sectionTitle}>FACILITIES AT BIT MESRA</Text>
          {FACILITIES.map((facility) => (
            <View key={facility.number} style={styles.facilityRow}>
              <Text style={styles.number}>{facility.number}</Text>
              <View style={styles.facilityCopy}>
                <Text style={styles.facilityTitle}>{facility.title}</Text>
                <Text style={styles.facilityDetail}>{facility.detail}</Text>
              </View>
            </View>
          ))}
        </View>

        <View style={styles.archivePanel}>
          <Text style={styles.sectionTitle}>PUBLIC RESEARCH ARCHIVE</Text>
          <Text style={styles.archiveIntro}>
            The opening screen stays lightweight. Research records load only when
            you choose a category.
          </Text>

          <View style={styles.metricRow}>
            <ArchiveMetric
              value={manifest.collectionCounts.achievements}
              label="Achievements"
            />
            <ArchiveMetric
              value={manifest.collectionCounts.publications}
              label="Publications"
            />
            <ArchiveMetric
              value={manifest.collectionCounts.people}
              label="People records"
            />
          </View>

          <View style={styles.actionRow}>
            <ArchiveButton
              active={archiveKind === "achievements"}
              label="Achievements"
              onPress={() => loadArchivePreview("achievements")}
            />
            <ArchiveButton
              active={archiveKind === "publications"}
              label="Publications"
              onPress={() => loadArchivePreview("publications")}
            />
          </View>

          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Open Faculty and Staff directory"
            onPress={() => router.push("/directory")}
            style={({ pressed }) => [
              styles.peopleButton,
              pressed && styles.pressed,
            ]}
          >
            <Text style={styles.peopleButtonText}>Researchers & faculty →</Text>
            <Text style={styles.peopleButtonMeta}>
              Opens the dedicated people directory instead of loading it here.
            </Text>
          </Pressable>

          {loadingArchive ? (
            <View style={styles.loadingBox}>
              <ActivityIndicator color="#B52661" />
              <Text style={styles.loadingText}>Loading a small local preview…</Text>
            </View>
          ) : archiveKind ? (
            <View style={styles.previewSection}>
              <View style={styles.previewHeader}>
                <Text style={styles.previewTitle}>
                  {archiveKind === "achievements"
                    ? "Achievement preview"
                    : "Publication preview"}
                </Text>
                <Text style={styles.previewCount}>
                  Showing {Math.min(visibleCount, previewItems.length)} of {selectedTotal}
                </Text>
              </View>

              {previewItems.slice(0, visibleCount).map((item) => (
                <View key={item.id} style={styles.previewCard}>
                  <Text style={styles.previewItemTitle}>{item.title}</Text>
                  {item.meta ? (
                    <Text style={styles.previewMeta}>{item.meta}</Text>
                  ) : null}
                  {item.summary ? (
                    <Text style={styles.previewSummary} numberOfLines={3}>
                      {item.summary}
                    </Text>
                  ) : null}
                </View>
              ))}
              {visibleCount < previewItems.length ? (
                <Pressable accessibilityRole="button" onPress={() => setVisibleCount((count) => count + RESEARCH_PAGE_SIZE)} style={styles.peopleButton}>
                  <Text style={styles.peopleButtonText}>Show {Math.min(RESEARCH_PAGE_SIZE, previewItems.length - visibleCount)} more →</Text>
                </Pressable>
              ) : null}
            </View>
          ) : null}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

function ArchiveMetric({ value, label }: { value: number; label: string }) {
  return (
    <View style={styles.metric}>
      <Text style={styles.metricValue}>{value}</Text>
      <Text style={styles.metricLabel}>{label}</Text>
    </View>
  );
}

function ArchiveButton({
  active,
  label,
  onPress,
}: {
  active: boolean;
  label: string;
  onPress: () => void;
}) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ selected: active }}
      onPress={onPress}
      style={({ pressed }) => [
        styles.archiveButton,
        active && styles.archiveButtonActive,
        pressed && styles.pressed,
      ]}
    >
      <Text
        style={[
          styles.archiveButtonText,
          active && styles.archiveButtonTextActive,
        ]}
      >
        {label}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#A9D5C4" },
  backdrop: {
    position: "absolute",
    width: "100%",
    height: 280,
    backgroundColor: "#D5DDDE",
  },
  photoScrim: { position: "absolute", width: "100%", height: 430 },
  container: { padding: 20, paddingBottom: 34, gap: 14 },
  hero: { minHeight: 290, justifyContent: "flex-end" },
  heroCopy: { paddingHorizontal: 2, paddingBottom: 9 },
  eyebrow: {
    color: "#205F75",
    fontSize: 10,
    fontWeight: "900",
    letterSpacing: 1.5,
  },
  title: {
    color: "#243B56",
    fontSize: 39,
    lineHeight: 43,
    fontWeight: "900",
    letterSpacing: -1.7,
  },
  lead: { color: "#5B424A", fontSize: 14, lineHeight: 21, maxWidth: 330 },
  facilityPanel: {
    marginTop: 16,
    borderRadius: 23,
    borderWidth: 1,
    borderColor: "rgba(181,34,71,0.28)",
    backgroundColor: "rgba(192,231,211,0.85)",
    padding: 17,
    gap: 12,
  },
  sectionTitle: {
    color: "#205F75",
    fontSize: 9,
    fontWeight: "900",
    letterSpacing: 1.2,
  },
  facilityRow: {
    flexDirection: "row",
    gap: 13,
    paddingVertical: 8,
    borderTopWidth: 1,
    borderTopColor: "rgba(132,119,120,0.24)",
  },
  number: { color: "#205F75", fontSize: 11, fontWeight: "900" },
  facilityCopy: { flex: 1, gap: 4 },
  facilityTitle: { color: "#243B56", fontSize: 14, fontWeight: "800" },
  facilityDetail: { color: "#574360", fontSize: 11, lineHeight: 16 },
  illustrationNote: {
    color: "#80666D",
    fontSize: 8,
    fontWeight: "800",
    letterSpacing: 0.6,
  },
  archivePanel: {
    marginTop: 8,
    borderRadius: 23,
    borderWidth: 1,
    borderColor: "rgba(195,41,89,0.28)",
    backgroundColor: "rgba(232,226,197,0.86)",
    padding: 16,
    gap: 13,
  },
  archiveIntro: { color: "#574360", fontSize: 11, lineHeight: 17 },
  metricRow: { flexDirection: "row", gap: 8 },
  metric: {
    flex: 1,
    minHeight: 70,
    justifyContent: "center",
    borderRadius: 16,
    padding: 10,
    backgroundColor: "rgba(130,202,188,0.28)",
  },
  metricValue: { color: "#243B56", fontSize: 18, fontWeight: "900" },
  metricLabel: { color: "#85666D", fontSize: 8, lineHeight: 11 },
  actionRow: { flexDirection: "row", gap: 8 },
  archiveButton: {
    flex: 1,
    minHeight: 42,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 15,
    borderWidth: 1,
    borderColor: "rgba(195,41,89,0.28)",
    backgroundColor: "rgba(130,202,188,0.28)",
  },
  archiveButtonActive: {
    backgroundColor: "rgba(163,38,59,0.10)",
    borderColor: "#B52661",
  },
  archiveButtonText: { color: "#5B424A", fontSize: 10, fontWeight: "800" },
  archiveButtonTextActive: { color: "#205F75" },
  peopleButton: {
    borderRadius: 16,
    padding: 13,
    backgroundColor: "rgba(255,239,231,0.94)",
    borderWidth: 1,
    borderColor: "rgba(132,119,120,0.25)",
    gap: 4,
  },
  peopleButtonText: { color: "#205F75", fontSize: 11, fontWeight: "900" },
  peopleButtonMeta: { color: "#85666D", fontSize: 9, lineHeight: 13 },
  loadingBox: {
    minHeight: 70,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 12,
  },
  loadingText: { color: "#574360", fontSize: 10 },
  previewSection: { gap: 8 },
  previewHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  previewTitle: { color: "#243B56", fontSize: 12, fontWeight: "900" },
  previewCount: { color: "#85666D", fontSize: 8, fontWeight: "700" },
  previewCard: {
    borderRadius: 16,
    padding: 12,
    gap: 4,
    backgroundColor: "rgba(232,226,197,0.86)",
    borderWidth: 1,
    borderColor: "rgba(132,119,120,0.25)",
  },
  previewItemTitle: { color: "#243B56", fontSize: 12, fontWeight: "800" },
  previewMeta: { color: "#205F75", fontSize: 8, fontWeight: "700" },
  previewSummary: { color: "#574360", fontSize: 10, lineHeight: 15 },
  pressed: { opacity: 0.72, transform: [{ scale: 0.99 }] },
});

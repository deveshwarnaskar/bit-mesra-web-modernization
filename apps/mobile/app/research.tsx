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
import { ArtBackdrop } from "../src/visual/ArtBackdrop";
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
      <Image source={SERVER_ART} resizeMode="cover" style={styles.backdrop} />
      <LinearGradient
        colors={["rgba(23,19,56,0.04)", "rgba(23,19,56,0.38)", "rgba(23,19,56,0.88)"]}
        style={styles.photoScrim}
        pointerEvents="none"
      />
      <ArtBackdrop variant="research" />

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
              <ActivityIndicator color="#A3263B" />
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
  screen: { flex: 1, backgroundColor: "#171338" },
  backdrop: {
    position: "absolute",
    width: "100%",
    height: 500,
    opacity: 0.72,
  },
  photoScrim: { position: "absolute", width: "100%", height: 570 },
  container: { padding: 20, paddingBottom: 34, gap: 14 },
  hero: { minHeight: 280, justifyContent: "flex-end" },
  heroCopy: { borderRadius: 22, padding: 16, backgroundColor: "rgba(14,10,36,0.76)", borderWidth: 1, borderColor: "rgba(189,245,107,0.34)" },
  eyebrow: {
    color: "#BDF56B",
    fontSize: 10,
    fontWeight: "900",
    letterSpacing: 1.5,
  },
  title: {
    color: "#FFF8F3",
    fontSize: 39,
    lineHeight: 43,
    fontWeight: "900",
    letterSpacing: -1.7,
  },
  lead: { color: "#DDD4EE", fontSize: 14, lineHeight: 21, maxWidth: 330 },
  facilityPanel: {
    marginTop: 16,
    borderRadius: 23,
    borderWidth: 1,
    borderColor: "rgba(189,245,107,0.30)",
    backgroundColor: "rgba(17,12,43,0.90)",
    padding: 17,
    gap: 12,
  },
  sectionTitle: {
    color: "#BDF56B",
    fontSize: 9,
    fontWeight: "900",
    letterSpacing: 1.2,
  },
  facilityRow: {
    flexDirection: "row",
    gap: 13,
    paddingVertical: 8,
    borderTopWidth: 1,
    borderTopColor: "rgba(189,245,107,0.16)",
  },
  number: { color: "#BDF56B", fontSize: 11, fontWeight: "900" },
  facilityCopy: { flex: 1, gap: 4 },
  facilityTitle: { color: "#FFF8F3", fontSize: 14, fontWeight: "800" },
  facilityDetail: { color: "#D8CDEC", fontSize: 11, lineHeight: 16 },
  illustrationNote: {
    color: "#BFAFDB",
    fontSize: 8,
    fontWeight: "800",
    letterSpacing: 0.6,
  },
  archivePanel: {
    marginTop: 8,
    borderRadius: 23,
    borderWidth: 1,
    borderColor: "rgba(128,104,240,0.32)",
    backgroundColor: "rgba(17,12,43,0.92)",
    padding: 16,
    gap: 13,
  },
  archiveIntro: { color: "#D8CDEC", fontSize: 11, lineHeight: 17 },
  metricRow: { flexDirection: "row", gap: 8 },
  metric: {
    flex: 1,
    minHeight: 70,
    justifyContent: "center",
    borderRadius: 16,
    padding: 10,
    backgroundColor: "rgba(29,22,59,0.92)",
  },
  metricValue: { color: "#FFF8F3", fontSize: 18, fontWeight: "900" },
  metricLabel: { color: "#C5B4E5", fontSize: 8, lineHeight: 11 },
  actionRow: { flexDirection: "row", gap: 8 },
  archiveButton: {
    flex: 1,
    minHeight: 42,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 15,
    borderWidth: 1,
    borderColor: "rgba(128,104,240,0.32)",
    backgroundColor: "rgba(29,22,59,0.92)",
  },
  archiveButtonActive: {
    backgroundColor: "rgba(255,112,95,0.15)",
    borderColor: "#FF705F",
  },
  archiveButtonText: { color: "#DDD4EE", fontSize: 10, fontWeight: "800" },
  archiveButtonTextActive: { color: "#BDF56B" },
  peopleButton: {
    borderRadius: 16,
    padding: 13,
    backgroundColor: "rgba(24,18,50,0.94)",
    borderWidth: 1,
    borderColor: "rgba(132,119,120,0.25)",
    gap: 4,
  },
  peopleButtonText: { color: "#BDF56B", fontSize: 11, fontWeight: "900" },
  peopleButtonMeta: { color: "#C5B4E5", fontSize: 9, lineHeight: 13 },
  loadingBox: {
    minHeight: 70,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 12,
  },
  loadingText: { color: "#D8CDEC", fontSize: 10 },
  previewSection: { gap: 8 },
  previewHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  previewTitle: { color: "#FFF8F3", fontSize: 12, fontWeight: "900" },
  previewCount: { color: "#C5B4E5", fontSize: 8, fontWeight: "700" },
  previewCard: {
    borderRadius: 16,
    padding: 12,
    gap: 4,
    backgroundColor: "rgba(17,12,43,0.92)",
    borderWidth: 1,
    borderColor: "rgba(132,119,120,0.25)",
  },
  previewItemTitle: { color: "#FFF8F3", fontSize: 12, fontWeight: "800" },
  previewMeta: { color: "#BDF56B", fontSize: 8, fontWeight: "700" },
  previewSummary: { color: "#D8CDEC", fontSize: 10, lineHeight: 15 },
  pressed: { opacity: 0.72, transform: [{ scale: 0.99 }] },
});

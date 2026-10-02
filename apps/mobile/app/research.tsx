import { Link } from "expo-router";
import { LinearGradient } from "expo-linear-gradient";
import { useMemo } from "react";
import { Image, ScrollView, StyleSheet, Text, View } from "react-native";
import SERVER_ART from "../assets/home/research-server-illustration.jpg";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import {
  GenericPublicPage,
  PublicInfoEmptyState,
  ResearchHighlights,
  createPublicInformationViewModel,
  resolvePageDocuments,
} from "../src/publicInfo";
const FACILITIES = [
  { number: "01", title: "NVIDIA-powered Centre of Excellence", detail: "Announced with eight B200 GPU systems for AI, robotics, data science and interdisciplinary research." },
  { number: "02", title: "Central Instrumentation Facility", detail: "Shared instrumentation supports material, chemical and physical characterization." },
  { number: "03", title: "Aerospace wind tunnels", detail: "Space Engineering & Rocketry hosts subsonic and supersonic test facilities." },
] as const;

export default function ResearchScreen() {
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const viewModel = useMemo(
    () => createPublicInformationViewModel(repository),
    [repository]
  );

  const resolvedDocs = useMemo(() => {
    if (!viewModel.researchPage?.documentIds) {
      return [];
    }
    return resolvePageDocuments(repository, viewModel.researchPage.documentIds);
  }, [repository, viewModel.researchPage?.documentIds]);

  const hasContent =
    Boolean(viewModel.researchPage) ||
    viewModel.achievementCount > 0 ||
    viewModel.publicationCount > 0 ||
    viewModel.researcherCount > 0;

  return (
    <View style={styles.screen}>
      <Image source={SERVER_ART} resizeMode="cover" style={styles.backdrop} />
      <LinearGradient colors={["rgba(4,8,31,0.48)", "#10153B", "#080D2B"]} style={StyleSheet.absoluteFill} pointerEvents="none" />
      <ScrollView contentContainerStyle={styles.container} showsVerticalScrollIndicator={false}>
      <View style={styles.homeLinkContainer}>
        <Link href="/" style={styles.homeLink} accessibilityRole="link">
          ← Return to Home
        </Link>
      </View>

      <Text style={styles.eyebrow}>03 / RESEARCH FRONTIER</Text>
      <Text accessibilityRole="header" style={styles.title}>Built for{"\n"}what's next.</Text>
      <Text style={styles.lead}>Compute, instruments and ideas across disciplines.</Text>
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
      <Text style={styles.illustrationNote}>CONCEPT ILLUSTRATION · NOT BIT SERVER FOOTAGE</Text>
      <Text style={styles.archiveLabel}>PUBLIC RESEARCH RECORDS</Text>
      <Text style={styles.archiveMeta}>{viewModel.publicationCount} publications · {viewModel.achievementCount} achievements in the reviewed snapshot</Text>

      {!hasContent ? (
        <PublicInfoEmptyState message="Research information is currently unavailable in the repository." />
      ) : (
        <View style={styles.contentStack}>
          {viewModel.researchPage ? (
            <GenericPublicPage
              page={viewModel.researchPage}
              documents={resolvedDocs}
            />
          ) : null}

          <ResearchHighlights
            achievements={viewModel.achievements}
            publications={viewModel.publications}
            researchers={viewModel.researchers}
          />
        </View>
      )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#080D2B" },
  backdrop: { position: "absolute", width: "100%", height: "100%", opacity: 0.73 },
  container: { padding: 20, paddingBottom: 34, gap: 14 },
  homeLinkContainer: { marginBottom: 4 },
  homeLink: { color: "#82ECFF", fontSize: 12, fontWeight: "800" },
  eyebrow: { color: "#83EAFF", fontSize: 10, fontWeight: "900", letterSpacing: 1.5 },
  title: { color: "#FFFFFF", fontSize: 39, lineHeight: 43, fontWeight: "900", letterSpacing: -1.7 },
  lead: { color: "#D9E5F8", fontSize: 14, lineHeight: 21, maxWidth: 330 },
  facilityPanel: { marginTop: 16, borderRadius: 23, borderWidth: 1,
    borderColor: "rgba(122,231,255,0.42)", backgroundColor: "rgba(9,18,48,0.86)", padding: 17, gap: 12 },
  sectionTitle: { color: "#83EAFF", fontSize: 9, fontWeight: "900", letterSpacing: 1.2 },
  facilityRow: { flexDirection: "row", gap: 13, paddingVertical: 8,
    borderTopWidth: 1, borderTopColor: "rgba(122,231,255,0.19)" },
  number: { color: "#83EAFF", fontSize: 11, fontWeight: "900" },
  facilityCopy: { flex: 1, gap: 4 },
  facilityTitle: { color: "#FFFFFF", fontSize: 14, fontWeight: "800" },
  facilityDetail: { color: "#C5D5EA", fontSize: 11, lineHeight: 16 },
  illustrationNote: { color: "#AEC7DA", fontSize: 8, fontWeight: "800", letterSpacing: 0.6 },
  archiveLabel: { color: "#83EAFF", fontSize: 10, fontWeight: "900", letterSpacing: 1.3, marginTop: 22 },
  archiveMeta: { color: "#CAD8EE", fontSize: 11, lineHeight: 16 },
  contentStack: { gap: 18 },
});

import { Link } from "expo-router";
import { LinearGradient } from "expo-linear-gradient";
import { useMemo } from "react";
import { Image, ScrollView, StyleSheet, Text, View } from "react-native";
import CAMPUS_LIFE from "../assets/home/life-at-bit.jpg";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import {
  GenericPublicPageStack,
  PublicInfoEmptyState,
  createPublicInformationViewModel,
} from "../src/publicInfo";

export default function CampusLifeScreen() {
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const viewModel = useMemo(
    () => createPublicInformationViewModel(repository),
    [repository]
  );
  const pages = viewModel.campusLifePages;

  return (
    <View style={styles.screen}>
      <Image source={CAMPUS_LIFE} resizeMode="cover" style={styles.backdrop} />
      <LinearGradient colors={["rgba(12,13,48,0.60)", "#10153B", "#080D2B"]} style={StyleSheet.absoluteFill} pointerEvents="none" />
      <ScrollView contentContainerStyle={styles.container} showsVerticalScrollIndicator={false}>
      <View style={styles.homeLinkContainer}>
        <Link href="/" style={styles.homeLink} accessibilityRole="link">
          ← Return to Home
        </Link>
      </View>
      <Text style={styles.eyebrow}>BIT MESRA / COMMUNITY</Text>
      <Text accessibilityRole="header" style={styles.title}>Life beyond{"\n"}the classroom.</Text>
      <Text style={styles.lead}>Activities, student facilities and the spaces that bring the campus together.</Text>
      <Text style={styles.count}>{pages.length} PUBLIC SOURCE PAGES</Text>
      {pages.length > 0 ? (
        <GenericPublicPageStack pages={pages} repository={repository} />
      ) : (
        <PublicInfoEmptyState message="Campus life information is currently unavailable in the repository." />
      )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#080D2B" },
  backdrop: { position: "absolute", width: "100%", height: "100%", opacity: 0.56 },
  container: { padding: 20, paddingBottom: 34, gap: 18 },
  homeLinkContainer: { marginBottom: 4 },
  homeLink: { color: "#82ECFF", fontSize: 12, fontWeight: "800" },
  eyebrow: { color: "#82ECFF", fontSize: 10, fontWeight: "900", letterSpacing: 1.4 },
  title: { color: "#FFFFFF", fontSize: 38, lineHeight: 43, fontWeight: "900", letterSpacing: -1.5 },
  lead: { color: "#D8E2F8", fontSize: 14, lineHeight: 21 },
  count: { color: "#82ECFF", fontSize: 9, fontWeight: "900", letterSpacing: 1.1, marginTop: 8 },
});

import { Link } from "expo-router";
import { LinearGradient } from "expo-linear-gradient";
import { useMemo } from "react";
import { Image, ScrollView, StyleSheet, Text, View } from "react-native";
import SCENE_ART from "../assets/home/life-at-bit.jpg";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import {
  GenericPublicPageStack,
  PublicInfoEmptyState,
  createPublicInformationViewModel,
} from "../src/publicInfo";

export default function PlacementsScreen() {
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const viewModel = useMemo(
    () => createPublicInformationViewModel(repository),
    [repository]
  );
  const pages = viewModel.placementsPages;

  return (
    <View style={styles.screen}>
      <Image source={SCENE_ART} resizeMode="cover" style={styles.backdrop} />
      <LinearGradient colors={["rgba(8,13,44,0.70)", "#10153B", "#080D2B"]} style={StyleSheet.absoluteFill} pointerEvents="none" />
      <ScrollView contentContainerStyle={styles.container} showsVerticalScrollIndicator={false}>
      <View style={styles.homeLinkContainer}>
        <Link href="/" style={styles.homeLink} accessibilityRole="link">
          ← Return to Home
        </Link>
      </View>
      <Text style={styles.eyebrow}>BIT MESRA / CAREERS</Text>
      <Text accessibilityRole="header" style={styles.title}>From campus to what’s next.</Text>
      <Text style={styles.lead}>Placement resources, public statistics and campus career information.</Text>
      <Text style={styles.count}>{pages.length} PUBLIC SOURCE PAGES</Text>
      {pages.length > 0 ? (
        <GenericPublicPageStack pages={pages} repository={repository} />
      ) : (
        <PublicInfoEmptyState message="Placements information is currently unavailable in the repository." />
      )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#080D2B" },
  backdrop: { position: "absolute", width: "100%", height: "100%", opacity: 0.57 },
  container: { padding: 20, paddingBottom: 34, gap: 18 },
  homeLinkContainer: { marginBottom: 4 },
  homeLink: { color: "#82ECFF", fontSize: 12, fontWeight: "800" },
  eyebrow: { color: "#82ECFF", fontSize: 10, fontWeight: "900", letterSpacing: 1.4 },
  title: { color: "#FFFFFF", fontSize: 36, lineHeight: 41, fontWeight: "900", letterSpacing: -1.5 },
  lead: { color: "#D8E2F8", fontSize: 14, lineHeight: 21 },
  count: { color: "#82ECFF", fontSize: 9, fontWeight: "900", letterSpacing: 1.1, marginTop: 8 },
});

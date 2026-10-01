import { Link } from "expo-router";
import { useMemo } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import {
  GenericPublicPageStack,
  PublicInfoEmptyState,
  PublicInfoHeader,
  createPublicInformationViewModel,
} from "../src/publicInfo";
import { theme } from "../src/theme";

export default function AboutScreen() {
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const viewModel = useMemo(
    () => createPublicInformationViewModel(repository),
    [repository]
  );
  const pages = viewModel.aboutPages;

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.container}>
      <View style={styles.homeLinkContainer}>
        <Link href="/" style={styles.homeLink} accessibilityRole="link">
          ← Return to Home
        </Link>
      </View>
      <PublicInfoHeader
        title="About BIT Mesra"
        eyebrow="Institute"
        description="Source-backed institute overview, history, vision, and mission pages from the public BIT Mesra site."
        badgeText={`${pages.length} source pages`}
      />
      {pages.length > 0 ? (
        <GenericPublicPageStack pages={pages} repository={repository} />
      ) : (
        <PublicInfoEmptyState message="About information is currently unavailable in the repository." />
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: theme.colors.background },
  container: { padding: theme.spacing.lg, gap: theme.spacing.lg },
  homeLinkContainer: { marginBottom: theme.spacing.md },
  homeLink: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    fontWeight: "700",
  },
});

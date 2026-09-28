import { Link } from "expo-router";
import { useMemo } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import { createDefaultFixtureRepository } from "../src/content";
import {
  GenericPublicPage,
  PublicInfoEmptyState,
  PublicInfoHeader,
  createPublicInformationViewModel,
  resolvePageDocuments,
} from "../src/publicInfo";
import { theme } from "../src/theme";

export default function CampusLifeScreen() {
  const repository = useMemo(() => createDefaultFixtureRepository(), []);
  const viewModel = useMemo(
    () => createPublicInformationViewModel(repository),
    [repository]
  );

  const resolvedDocs = useMemo(() => {
    if (!viewModel.campusLifePage?.documentIds) {
      return [];
    }
    return resolvePageDocuments(repository, viewModel.campusLifePage.documentIds);
  }, [repository, viewModel.campusLifePage?.documentIds]);

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.container}>
      <View style={styles.homeLinkContainer}>
        <Link href="/" style={styles.homeLink} accessibilityRole="link">
          ← Return to Home
        </Link>
      </View>

      <PublicInfoHeader
        title="Campus Life"
        eyebrow="Community"
        description="Student amenities, housing, recreational facilities, and campus culture."
      />

      {viewModel.campusLifePage ? (
        <GenericPublicPage
          page={viewModel.campusLifePage}
          documents={resolvedDocs}
        />
      ) : (
        <PublicInfoEmptyState message="Campus life information is currently unavailable in the repository." />
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: theme.colors.background,
  },
  container: {
    padding: theme.spacing.lg,
  },
  homeLinkContainer: {
    marginBottom: theme.spacing.md,
  },
  homeLink: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    fontWeight: "700",
  },
});

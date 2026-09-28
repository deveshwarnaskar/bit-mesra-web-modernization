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

export default function PlacementsScreen() {
  const repository = useMemo(() => createDefaultFixtureRepository(), []);
  const viewModel = useMemo(
    () => createPublicInformationViewModel(repository),
    [repository]
  );

  const resolvedDocs = useMemo(() => {
    if (!viewModel.placementsPage?.documentIds) {
      return [];
    }
    return resolvePageDocuments(repository, viewModel.placementsPage.documentIds);
  }, [repository, viewModel.placementsPage?.documentIds]);

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.container}>
      <View style={styles.homeLinkContainer}>
        <Link href="/" style={styles.homeLink} accessibilityRole="link">
          ← Return to Home
        </Link>
      </View>

      <PublicInfoHeader
        title="Training & Placements"
        eyebrow="Careers"
        description="Corporate recruitment records, industry partnerships, and career support."
      />

      {viewModel.placementsPage ? (
        <GenericPublicPage
          page={viewModel.placementsPage}
          documents={resolvedDocs}
        />
      ) : (
        <PublicInfoEmptyState message="Placements information is currently unavailable in the repository." />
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

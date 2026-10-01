import { Link } from "expo-router";
import { useMemo } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import {
  GenericPublicPage,
  PublicInfoEmptyState,
  PublicInfoHeader,
  ResearchHighlights,
  createPublicInformationViewModel,
  resolvePageDocuments,
} from "../src/publicInfo";
import { theme } from "../src/theme";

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
    <ScrollView style={styles.screen} contentContainerStyle={styles.container}>
      <View style={styles.homeLinkContainer}>
        <Link href="/" style={styles.homeLink} accessibilityRole="link">
          ← Return to Home
        </Link>
      </View>

      <PublicInfoHeader
        title="Research & Innovation"
        eyebrow="Discovery"
        description="Scholarly publications, research initiatives, and laboratory facilities."
        badgeText={`${viewModel.publicationCount} publications · ${viewModel.achievementCount} achievements`}
      />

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
  contentStack: {
    gap: theme.spacing.lg,
  },
});

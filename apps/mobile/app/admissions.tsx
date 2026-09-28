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

export default function AdmissionsScreen() {
  const repository = useMemo(() => createDefaultFixtureRepository(), []);
  const viewModel = useMemo(
    () => createPublicInformationViewModel(repository),
    [repository]
  );

  const resolvedDocs = useMemo(() => {
    if (!viewModel.admissionsPage?.documentIds) {
      return [];
    }
    return resolvePageDocuments(repository, viewModel.admissionsPage.documentIds);
  }, [repository, viewModel.admissionsPage?.documentIds]);

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.container}>
      <View style={styles.homeLinkContainer}>
        <Link href="/" style={styles.homeLink} accessibilityRole="link">
          ← Return to Home
        </Link>
      </View>

      <PublicInfoHeader
        title="Admissions"
        eyebrow="Enrollment"
        description="Degree programs, eligibility criteria, and enrollment procedures."
      />

      {viewModel.admissionsPage ? (
        <GenericPublicPage
          page={viewModel.admissionsPage}
          documents={resolvedDocs}
        />
      ) : (
        <PublicInfoEmptyState message="Admissions information is currently unavailable in the repository." />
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

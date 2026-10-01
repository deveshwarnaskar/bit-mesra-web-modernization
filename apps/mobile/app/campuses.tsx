import { Link } from "expo-router";
import { useMemo, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import {
  CampusCard,
  CampusDetail,
  PublicInfoEmptyState,
  PublicInfoHeader,
  createPublicInformationViewModel,
  type CampusPresentationModel,
} from "../src/publicInfo";
import { theme } from "../src/theme";

export default function CampusesScreen() {
  const [selectedCampusId, setSelectedCampusId] = useState<string | null>(null);

  const repository = useMemo(() => createDefaultContentRepository(), []);
  const viewModel = useMemo(
    () => createPublicInformationViewModel(repository),
    [repository]
  );

  const selectedCampus = useMemo(() => {
    if (!selectedCampusId) return null;
    return viewModel.campuses.find((c) => c.id === selectedCampusId) || null;
  }, [selectedCampusId, viewModel.campuses]);

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.container}>
      <View style={styles.homeLinkContainer}>
        <Link href="/" style={styles.homeLink} accessibilityRole="link">
          ← Return to Home
        </Link>
      </View>

      <PublicInfoHeader
        title="Campuses & Public Contacts"
        eyebrow="Locations"
        description="Main campus and extension center locations, facilities, and official public contact channels."
        badgeText={`${viewModel.campusCount} ${viewModel.campusCount === 1 ? "campus" : "campuses"}`}
      />

      {selectedCampus ? (
        <CampusDetail
          campus={selectedCampus}
          onBack={() => setSelectedCampusId(null)}
        />
      ) : viewModel.campuses.length === 0 ? (
        <PublicInfoEmptyState message="No campus records or contact channels currently listed in the repository." />
      ) : (
        <View style={styles.listContainer}>
          {viewModel.campuses.map((campus: CampusPresentationModel) => (
            <CampusCard
              key={campus.id}
              campus={campus}
              onSelect={(c) => setSelectedCampusId(c.id)}
            />
          ))}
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
  listContainer: {
    gap: theme.spacing.sm,
  },
});

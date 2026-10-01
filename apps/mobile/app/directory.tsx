import { Link } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import {
  DirectoryEmptyState,
  DirectoryHeader,
  DirectoryStatStrip,
  PersonCard,
  PersonDetail,
  createDirectoryViewModel,
  resolvePersonCampuses,
  resolvePersonDepartments,
  type DirectoryPersonCardModel,
} from "../src/directory";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import { theme } from "../src/theme";

export default function DirectoryScreen() {
  const repository = createDefaultContentRepository();
  const viewModel = createDirectoryViewModel(repository);

  const [selectedPerson, setSelectedPerson] =
    useState<DirectoryPersonCardModel | null>(null);

  const handleSelectPerson = (person: DirectoryPersonCardModel) => {
    setSelectedPerson(person);
  };

  const handleBackToDirectory = () => {
    setSelectedPerson(null);
  };

  return (
    <SafeAreaView style={styles.safeArea} edges={["left", "right", "bottom"]}>
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <DirectoryHeader />

        <DirectoryStatStrip
          peopleCount={viewModel.peopleCount}
          departmentCount={viewModel.departmentCount}
          campusCount={viewModel.campusCount}
        />

        {selectedPerson ? (
          <PersonDetail
            person={selectedPerson}
            resolvedDepartments={resolvePersonDepartments(
              repository,
              selectedPerson.departmentIds
            )}
            resolvedCampuses={resolvePersonCampuses(
              repository,
              selectedPerson.campusIds
            )}
            onBack={handleBackToDirectory}
          />
        ) : viewModel.people.length > 0 ? (
          <View style={styles.cardList}>
            {viewModel.people.map((person) => (
              <PersonCard
                key={person.id}
                person={person}
                resolvedDepartments={resolvePersonDepartments(
                  repository,
                  person.departmentIds
                )}
                resolvedCampuses={resolvePersonCampuses(
                  repository,
                  person.campusIds
                )}
                onSelect={handleSelectPerson}
              />
            ))}
          </View>
        ) : (
          <DirectoryEmptyState message="No directory records available in fixture repository." />
        )}

        <Link href="/" asChild accessibilityRole="link">
          <Pressable
            accessibilityRole="link"
            accessibilityLabel="Return to home screen"
            style={styles.backButton}
          >
            <Text style={styles.backButtonText}>← Return to Home</Text>
          </Pressable>
        </Link>
      </ScrollView>
      <StatusBar style="dark" />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: theme.colors.background,
  },
  scrollContent: {
    paddingHorizontal: theme.spacing.lg,
    paddingVertical: theme.spacing.lg,
    gap: theme.spacing.lg,
    maxWidth: 640,
    width: "100%",
    alignSelf: "center",
  },
  cardList: {
    gap: theme.spacing.md,
  },
  backButton: {
    minHeight: 44,
    justifyContent: "center",
    alignItems: "center",
    borderRadius: theme.radii.md,
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    paddingHorizontal: theme.spacing.md,
    paddingVertical: theme.spacing.sm,
    marginTop: theme.spacing.sm,
  },
  backButtonText: {
    ...theme.typography.body,
    fontWeight: "600",
    color: theme.colors.accent,
  },
});

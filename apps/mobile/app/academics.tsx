import { useState } from "react";
import { Link } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import {
  AcademicEmptyState,
  AcademicsHeader,
  AcademicStatStrip,
  DepartmentCard,
  DepartmentDetail,
  ProgramCard,
  ProgramDetail,
  createAcademicCatalogViewModel,
  resolveRelatedDepartments,
  resolveRelatedPrograms,
  type AcademicDepartmentCardModel,
  type AcademicProgramCardModel,
} from "../src/academics";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import { theme } from "../src/theme";

type ActiveTab = "departments" | "programs";

export default function AcademicsScreen() {
  const repository = createDefaultContentRepository();
  const viewModel = createAcademicCatalogViewModel(repository);

  const [activeTab, setActiveTab] = useState<ActiveTab>("departments");
  const [selectedDepartment, setSelectedDepartment] =
    useState<AcademicDepartmentCardModel | null>(null);
  const [selectedProgram, setSelectedProgram] =
    useState<AcademicProgramCardModel | null>(null);

  const handleSelectDepartment = (dept: AcademicDepartmentCardModel) => {
    setSelectedDepartment(dept);
    setSelectedProgram(null);
  };

  const handleSelectProgram = (prog: AcademicProgramCardModel) => {
    setSelectedProgram(prog);
    setSelectedDepartment(null);
  };

  const handleSelectProgramById = (programId: string) => {
    const prog = viewModel.programs.find((p) => p.id === programId);
    if (prog) {
      setActiveTab("programs");
      setSelectedProgram(prog);
      setSelectedDepartment(null);
    }
  };

  const handleSelectDepartmentById = (departmentId: string) => {
    const dept = viewModel.departments.find((d) => d.id === departmentId);
    if (dept) {
      setActiveTab("departments");
      setSelectedDepartment(dept);
      setSelectedProgram(null);
    }
  };

  const handleTabChange = (tab: ActiveTab) => {
    setActiveTab(tab);
    setSelectedDepartment(null);
    setSelectedProgram(null);
  };

  return (
    <SafeAreaView style={styles.safeArea} edges={["left", "right", "bottom"]}>
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <AcademicsHeader />

        <AcademicStatStrip
          departmentCount={viewModel.departmentCount}
          programCount={viewModel.programCount}
          campusCount={viewModel.campusCount}
        />

        {/* Detail view when an item is selected */}
        {selectedDepartment ? (
          <DepartmentDetail
            department={selectedDepartment}
            relatedPrograms={resolveRelatedPrograms(
              repository,
              selectedDepartment.programIds
            )}
            onBack={() => setSelectedDepartment(null)}
            onSelectProgram={handleSelectProgramById}
          />
        ) : selectedProgram ? (
          <ProgramDetail
            program={selectedProgram}
            relatedDepartments={resolveRelatedDepartments(
              repository,
              selectedProgram.departmentIds
            )}
            onBack={() => setSelectedProgram(null)}
            onSelectDepartment={handleSelectDepartmentById}
          />
        ) : (
          /* Catalog view with Segmented Controls */
          <View style={styles.catalogContainer}>
            <View style={styles.segmentedControlGroup}>
              <Pressable
                accessibilityRole="button"
                accessibilityState={{ selected: activeTab === "departments" }}
                accessibilityLabel="Show Departments catalog"
                style={({ pressed }) => [
                  styles.segmentedButton,
                  activeTab === "departments" && styles.segmentedButtonActive,
                  pressed && styles.pressed,
                ]}
                onPress={() => handleTabChange("departments")}
              >
                <Text
                  style={[
                    styles.segmentedButtonText,
                    activeTab === "departments" &&
                      styles.segmentedButtonTextActive,
                  ]}
                >
                  Departments ({viewModel.departmentCount})
                </Text>
              </Pressable>

              <Pressable
                accessibilityRole="button"
                accessibilityState={{ selected: activeTab === "programs" }}
                accessibilityLabel="Show Programmes catalog"
                style={({ pressed }) => [
                  styles.segmentedButton,
                  activeTab === "programs" && styles.segmentedButtonActive,
                  pressed && styles.pressed,
                ]}
                onPress={() => handleTabChange("programs")}
              >
                <Text
                  style={[
                    styles.segmentedButtonText,
                    activeTab === "programs" &&
                      styles.segmentedButtonTextActive,
                  ]}
                >
                  Programmes ({viewModel.programCount})
                </Text>
              </Pressable>
            </View>

            {activeTab === "departments" ? (
              viewModel.departments.length > 0 ? (
                <View style={styles.cardList}>
                  {viewModel.departments.map((dept) => (
                    <DepartmentCard
                      key={dept.id}
                      department={dept}
                      onSelect={handleSelectDepartment}
                    />
                  ))}
                </View>
              ) : (
                <AcademicEmptyState message="No departments available in fixture repository." />
              )
            ) : viewModel.programs.length > 0 ? (
              <View style={styles.cardList}>
                {viewModel.programs.map((prog) => (
                  <ProgramCard
                    key={prog.id}
                    program={prog}
                    onSelect={handleSelectProgram}
                  />
                ))}
              </View>
            ) : (
              <AcademicEmptyState message="No programmes available in fixture repository." />
            )}
          </View>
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
  catalogContainer: {
    gap: theme.spacing.md,
  },
  segmentedControlGroup: {
    flexDirection: "row",
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: 4,
    gap: 4,
  },
  segmentedButton: {
    flex: 1,
    minHeight: 44,
    justifyContent: "center",
    alignItems: "center",
    borderRadius: theme.radii.md,
    paddingHorizontal: theme.spacing.sm,
  },
  segmentedButtonActive: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
  },
  segmentedButtonText: {
    ...theme.typography.body,
    fontSize: 14,
    fontWeight: "600",
    color: theme.colors.textMuted,
  },
  segmentedButtonTextActive: {
    color: theme.colors.accent,
  },
  pressed: {
    opacity: 0.85,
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

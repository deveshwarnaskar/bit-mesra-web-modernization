import { useMemo, useState } from "react";
import { LinearGradient } from "expo-linear-gradient";
import { router } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { Image, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import {
  AcademicEmptyState,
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
import CAMPUS_AERIAL from "../assets/home/campus-aerial.jpeg";

type ActiveTab = "departments" | "programs";

export default function AcademicsScreen() {
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const viewModel = useMemo(() => createAcademicCatalogViewModel(repository), [repository]);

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
    <SafeAreaView style={styles.safeArea} edges={["top", "left", "right"]}>
      <Image source={CAMPUS_AERIAL} resizeMode="cover" style={styles.backdrop} />
      <LinearGradient colors={["rgba(5,10,35,0.70)", "#10153B", "#080D2B"]} style={StyleSheet.absoluteFill} pointerEvents="none" />
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.cover}>
          <Text style={styles.coverEyebrow}>01 / BIT MESRA · ACADEMICS</Text>
          <Text accessibilityRole="header" style={styles.coverTitle}>Ideas take{"\n"}shape here.</Text>
          <Text style={styles.coverLead}>Explore the departments, programmes and people building what comes next.</Text>
          <Text style={styles.coverCue}>SCROLL TO EXPLORE  ↓</Text>
        </View>

        <AcademicStatStrip
          departmentCount={viewModel.departmentCount}
          programCount={viewModel.programCount}
          campusCount={viewModel.campusCount}
        />
        <Text style={styles.disclosure}>UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE · REVIEWED PUBLIC SNAPSHOT</Text>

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
              <Pressable accessibilityRole="button" accessibilityLabel="Explore Faculty directory"
                onPress={() => router.push("/directory")} style={styles.segmentedButton}>
                <Text style={styles.segmentedButtonText}>Faculty ↗</Text>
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

       </ScrollView>
      <StatusBar style="light" />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: "#080D2B",
  },
  backdrop: { position: "absolute", width: "100%", height: "100%", opacity: 0.55 },
  scrollContent: {
    paddingHorizontal: theme.spacing.lg,
    paddingTop: 18,
    paddingBottom: 28,
    gap: theme.spacing.lg,
    maxWidth: 640,
    width: "100%",
    alignSelf: "center",
  },
  cover: { minHeight: 266, justifyContent: "flex-end", paddingBottom: 22 },
  coverEyebrow: { color: "#86EAFF", fontSize: 10, fontWeight: "900", letterSpacing: 1.5 },
  coverTitle: { color: "#FFFFFF", fontSize: 41, lineHeight: 44, fontWeight: "900",
    letterSpacing: -1.8, marginTop: 15 },
  coverLead: { color: "#DDE9F9", fontSize: 14, lineHeight: 20, maxWidth: 320, marginTop: 12 },
  coverCue: { color: "#9FEFFF", fontSize: 9, fontWeight: "900", letterSpacing: 1.2, marginTop: 22 },
  disclosure: { color: "#A6BBDC", fontSize: 8, fontWeight: "700", letterSpacing: 0.5, marginTop: -6 },
  catalogContainer: {
    gap: theme.spacing.md,
  },
  segmentedControlGroup: {
    flexDirection: "row",
    backgroundColor: "rgba(15,22,56,0.86)",
    borderColor: "rgba(121,219,255,0.32)",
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
    backgroundColor: "rgba(99,224,255,0.21)",
    borderColor: "rgba(121,219,255,0.42)",
    borderWidth: 1,
  },
  segmentedButtonText: {
    ...theme.typography.body,
    fontSize: 11,
    fontWeight: "800",
    color: "#BBC9E6",
  },
  segmentedButtonTextActive: {
    color: "#FFFFFF",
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
    backgroundColor: "rgba(15,22,56,0.86)",
    borderColor: "rgba(121,219,255,0.32)",
    borderWidth: 1,
    paddingHorizontal: theme.spacing.md,
    paddingVertical: theme.spacing.sm,
    marginTop: theme.spacing.sm,
  },
  backButtonText: {
    ...theme.typography.body,
    fontWeight: "600",
    color: "#79E9FF",
  },
});

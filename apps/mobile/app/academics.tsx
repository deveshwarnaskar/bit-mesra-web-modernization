import { useMemo, useState } from "react";
import { LinearGradient } from "expo-linear-gradient";
import { router } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { Image, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import {
  AcademicEmptyState,
  DepartmentCard,
  DepartmentDetail,
  ProgramDetail,
  createAcademicCatalogViewModel,
  isMesraDepartmentRecord,
  mapDepartmentToCardModel,
  resolveRelatedDepartments,
  resolveRelatedPrograms,
  type AcademicDepartmentCardModel,
  type AcademicProgramCardModel,
} from "../src/academics";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import { theme } from "../src/theme";
import AUDITORIUM_PHOTO from "../assets/home/user-background-2.jpg";
import { ArtBackdrop } from "../src/visual/ArtBackdrop";

export default function AcademicsScreen() {
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const viewModel = useMemo(() => createAcademicCatalogViewModel(repository), [repository]);
  const mesraDepartments = useMemo(() => repository.list("departments")
    .filter(isMesraDepartmentRecord)
    .map(mapDepartmentToCardModel)
    .map((dept) => dept.title === "About QEDS" ? { ...dept, title: "Quantitative Economics and Data Science" } : dept), [repository]);

  const [selectedDepartment, setSelectedDepartment] =
    useState<AcademicDepartmentCardModel | null>(null);
  const [selectedProgram, setSelectedProgram] =
    useState<AcademicProgramCardModel | null>(null);

  const handleSelectDepartment = (dept: AcademicDepartmentCardModel) => {
    setSelectedDepartment(dept);
    setSelectedProgram(null);
  };

  const handleSelectProgramById = (programId: string) => {
    const prog = viewModel.programs.find((p) => p.id === programId);
    if (prog) {
      setSelectedProgram(prog);
      setSelectedDepartment(null);
    }
  };

  const handleSelectDepartmentById = (departmentId: string) => {
    const dept = mesraDepartments.find((d) => d.id === departmentId);
    if (dept) {
      setSelectedDepartment(dept);
      setSelectedProgram(null);
    }
  };

  return (
    <SafeAreaView style={styles.safeArea} edges={["top", "left", "right"]}>
      <Image source={AUDITORIUM_PHOTO} resizeMode="cover" style={styles.backdrop} />
      <LinearGradient colors={["rgba(23,19,56,0.08)", "rgba(23,19,56,0.48)", "#171338"]} style={styles.heroScrim} pointerEvents="none" />
      <ArtBackdrop variant="academics" />
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.cover}>
          <View style={styles.coverCopy}>
            <Text style={styles.coverEyebrow}>01 / BIT MESRA · DEPARTMENTS & FACULTY</Text>
            <Text accessibilityRole="header" style={styles.coverTitle}>Ideas take{"\n"}shape here.</Text>
            <Text style={styles.coverLead}>Meet the departments and people building what comes next.</Text>
            <Text style={styles.coverCue}>SCROLL TO EXPLORE  ↓</Text>
          </View>
        </View>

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
                accessibilityState={{ selected: true }}
                accessibilityLabel="Show Departments catalog"
                style={({ pressed }) => [
                  styles.segmentedButton,
                  styles.segmentedButtonActive,
                  pressed && styles.pressed,
                ]}
                onPress={() => { setSelectedDepartment(null); setSelectedProgram(null); }}
              >
                <Text
                  style={[
                    styles.segmentedButtonText,
                    styles.segmentedButtonTextActive,
                  ]}
                >
                  Departments
                </Text>
              </Pressable>

              <Pressable
                accessibilityRole="button"
                accessibilityState={{ selected: false }}
                accessibilityLabel="Show Faculty directory"
                style={({ pressed }) => [
                  styles.segmentedButton,
                  pressed && styles.pressed,
                ]}
                onPress={() => router.push("/directory")}
              >
                <Text
                  style={[
                    styles.segmentedButtonText,
                  ]}
                >
                  Faculty
                </Text>
              </Pressable>
            </View>

            {mesraDepartments.length > 0 ? (
              <View style={styles.cardList}>
                {mesraDepartments.map((dept) => (
                  <DepartmentCard key={dept.id} department={dept} onSelect={handleSelectDepartment} />
                ))}
              </View>
            ) : (
              <AcademicEmptyState message="No department pages are available in the current public snapshot." />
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
    backgroundColor: "#171338",
  },
  backdrop: { position: "absolute", width: "100%", height: 430, opacity: 0.68 },
  heroScrim: { position: "absolute", width: "100%", height: 430 },
  scrollContent: {
    paddingHorizontal: theme.spacing.lg,
    paddingTop: 18,
    paddingBottom: 28,
    gap: theme.spacing.lg,
    maxWidth: 640,
    width: "100%",
    alignSelf: "center",
  },
  cover: { minHeight: 315, justifyContent: "flex-end", paddingBottom: 12 },
  coverCopy: { padding: 18, borderRadius: 20, backgroundColor: "rgba(33,24,77,0.78)", borderWidth: 1, borderColor: "rgba(189,245,107,0.28)" },
  coverEyebrow: { color: "#BDF56B", fontSize: 10, fontWeight: "900", letterSpacing: 1.5 },
  coverTitle: { color: "#FFF8F3", fontSize: 41, lineHeight: 44, fontWeight: "900",
    letterSpacing: -1.8, marginTop: 15 },
  coverLead: { color: "#DDD4EE", fontSize: 14, lineHeight: 20, maxWidth: 320, marginTop: 12 },
  coverCue: { color: "#BDF56B", fontSize: 9, fontWeight: "900", letterSpacing: 1.2, marginTop: 22 },
  disclosure: { color: "#BFAFDB", fontSize: 8, fontWeight: "700", letterSpacing: 0.5, marginTop: -6 },
  catalogContainer: {
    gap: theme.spacing.md,
  },
  segmentedControlGroup: {
    flexDirection: "row",
    backgroundColor: "rgba(35,27,82,0.90)",
    borderColor: "rgba(128,104,240,0.34)",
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
    backgroundColor: "rgba(255,112,95,0.18)",
    borderColor: "rgba(255,112,95,0.48)",
    borderWidth: 1,
  },
  segmentedButtonText: {
    ...theme.typography.body,
    fontSize: 11,
    fontWeight: "800",
    color: "#D8CDEC",
  },
  segmentedButtonTextActive: {
    color: "#FFF8F3",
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
    backgroundColor: "rgba(35,27,82,0.90)",
    borderColor: "rgba(128,104,240,0.34)",
    borderWidth: 1,
    paddingHorizontal: theme.spacing.md,
    paddingVertical: theme.spacing.sm,
    marginTop: theme.spacing.sm,
  },
  backButtonText: {
    ...theme.typography.body,
    fontWeight: "600",
    color: "#BDF56B",
  },
});

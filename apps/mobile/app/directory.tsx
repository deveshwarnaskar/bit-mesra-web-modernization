import { useMemo, useState } from "react";
import { LinearGradient } from "expo-linear-gradient";
import { Link } from "expo-router";
import {
  Image,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import CAMPUS_AERIAL from "../assets/home/campus-aerial.jpeg";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import {
  createDirectoryViewModel,
  resolvePersonCampuses,
  resolvePersonDepartments,
  type DirectoryPersonCardModel,
} from "../src/directory";

export default function FacultyScreen() {
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const viewModel = useMemo(() => createDirectoryViewModel(repository), [repository]);
  const [query, setQuery] = useState("");
  const [visibleCount, setVisibleCount] = useState(20);
  const [selectedPerson, setSelectedPerson] = useState<DirectoryPersonCardModel | null>(null);

  const filteredPeople = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return viewModel.people;

    return viewModel.people.filter((person) => {
      const departmentNames = resolvePersonDepartments(
        repository,
        person.departmentIds,
      ).map((item) => item.title);
      const haystack = [
        person.title,
        person.designation,
        person.role,
        person.qualifications,
        person.officeAddress,
        ...person.emailAddresses,
        ...person.phoneNumbers,
        ...person.researchAreas,
        ...departmentNames,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return haystack.includes(normalized);
    });
  }, [query, repository, viewModel.people]);

  if (selectedPerson) {
    const departments = resolvePersonDepartments(repository, selectedPerson.departmentIds);
    const campuses = resolvePersonCampuses(repository, selectedPerson.campusIds);

    return (
      <SafeAreaView style={styles.safeArea} edges={["top", "left", "right"]}>
        <Image source={CAMPUS_AERIAL} resizeMode="cover" style={styles.backdrop} />
        <LinearGradient colors={["rgba(246,244,241,0.74)", "#F6F4F1", "#F6F4F1"]} style={StyleSheet.absoluteFill} pointerEvents="none" />
        <ScrollView contentContainerStyle={styles.detailContent}>
          <Pressable
            accessibilityRole="button"
            onPress={() => setSelectedPerson(null)}
            style={styles.backButton}
          >
            <Text style={styles.backText}>← Faculty</Text>
          </Pressable>

          <View style={styles.profileHeader}>
            {selectedPerson.profileImageUrl ? (
              <Image
                source={{ uri: selectedPerson.profileImageUrl }}
                style={styles.profileImageLarge}
                resizeMode="cover"
              />
            ) : (
              <View style={styles.profileFallbackLarge}>
                <Text style={styles.profileInitialLarge}>
                  {selectedPerson.title.slice(0, 1).toUpperCase()}
                </Text>
              </View>
            )}
            <View style={styles.profileCopy}>
              <Text style={styles.detailEyebrow}>FACULTY & STAFF</Text>
              <Text accessibilityRole="header" style={styles.detailName}>
                {selectedPerson.title}
              </Text>
              {selectedPerson.designation ? (
                <Text style={styles.detailDesignation}>{selectedPerson.designation}</Text>
              ) : null}
            </View>
          </View>

          {departments.length > 0 ? (
            <DetailBlock label="DEPARTMENT" value={departments.map((d) => d.title).join(" · ")} />
          ) : null}
          {selectedPerson.emailAddresses.length > 0 ? (
            <DetailBlock label="EMAIL" value={selectedPerson.emailAddresses.join("\n")} accent />
          ) : null}
          {selectedPerson.phoneNumbers.length > 0 ? (
            <DetailBlock label="PHONE" value={selectedPerson.phoneNumbers.join(" · ")} accent />
          ) : null}
          {selectedPerson.officeAddress ? (
            <DetailBlock label="OFFICE" value={selectedPerson.officeAddress} />
          ) : null}
          {selectedPerson.researchAreas.length > 0 ? (
            <DetailBlock label="RESEARCH" value={selectedPerson.researchAreas.join(" · ")} />
          ) : null}
          {selectedPerson.qualifications ? (
            <DetailBlock label="QUALIFICATIONS" value={selectedPerson.qualifications} />
          ) : null}
          {campuses.length > 0 ? (
            <DetailBlock label="CAMPUS" value={campuses.map((c) => c.title).join(" · ")} />
          ) : null}
        </ScrollView>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.safeArea} edges={["top", "left", "right"]}>
      <Image source={CAMPUS_AERIAL} resizeMode="cover" style={styles.backdrop} />
      <LinearGradient colors={["rgba(246,244,241,0.74)", "#F6F4F1", "#F6F4F1"]} style={StyleSheet.absoluteFill} pointerEvents="none" />
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <View style={styles.header}>
          <Text style={styles.eyebrow}>01 / ACADEMICS · FACULTY</Text>
          <Text accessibilityRole="header" style={styles.title}>Find people</Text>
          <Text style={styles.subtitle}>
            Search names, departments, roles and official contact information.
          </Text>
        </View>

        <View style={styles.catalogTabs}>
          <Link href="/academics" accessibilityRole="link" style={styles.catalogTabText}>Departments</Link>
          <View style={styles.catalogTabActive}><Text style={styles.catalogTabActiveText}>Faculty</Text></View>
        </View>
        <View style={styles.searchShell}>
          <Text style={styles.searchIcon}>⌕</Text>
          <TextInput
            accessibilityLabel="Search faculty and staff"
            value={query}
            onChangeText={(value) => { setQuery(value); setVisibleCount(20); }}
            placeholder="Search faculty, staff, department…"
            placeholderTextColor="#708596"
            style={styles.searchInput}
            autoCapitalize="none"
            autoCorrect={false}
          />
          {query ? (
            <Pressable accessibilityRole="button" onPress={() => setQuery("")}>
              <Text style={styles.clearText}>×</Text>
            </Pressable>
          ) : null}
        </View>

        <View style={styles.resultHeader}>
          <Text style={styles.resultLabel}>PEOPLE</Text>
          <Text style={styles.resultCount}>{filteredPeople.length} results</Text>
        </View>

        <View style={styles.list}>
          {filteredPeople.slice(0, visibleCount).map((person) => {
            const departments = resolvePersonDepartments(repository, person.departmentIds);
            const contact = person.emailAddresses[0] || person.phoneNumbers[0];
            return (
              <Pressable
                key={person.id}
                accessibilityRole="button"
                accessibilityLabel={"Open faculty profile for " + person.title}
                onPress={() => setSelectedPerson(person)}
                style={({ pressed }) => [styles.personCard, pressed && styles.pressed]}
              >
                {person.profileImageUrl ? (
                  <Image
                    source={{ uri: person.profileImageUrl }}
                    style={styles.profileImage}
                    resizeMode="cover"
                  />
                ) : (
                  <View style={styles.profileFallback}>
                    <Text style={styles.profileInitial}>
                      {person.title.slice(0, 1).toUpperCase()}
                    </Text>
                  </View>
                )}
                <View style={styles.personCopy}>
                  <Text style={styles.personName} numberOfLines={1}>{person.title}</Text>
                  <Text style={styles.personMeta} numberOfLines={1}>
                    {[person.designation, departments[0]?.title].filter(Boolean).join(" · ") || "BIT Mesra"}
                  </Text>
                  {contact ? <Text style={styles.contact} numberOfLines={1}>{contact}</Text> : null}
                </View>
                <Text style={styles.chevron}>›</Text>
              </Pressable>
            );
          })}
        </View>
        {filteredPeople.length > visibleCount ? (
          <Pressable accessibilityRole="button" onPress={() => setVisibleCount((count) => count + 20)} style={styles.loadMore}>
            <Text style={styles.catalogTabActiveText}>Show 20 more people →</Text>
          </Pressable>
        ) : null}
      </ScrollView>
    </SafeAreaView>
  );
}

function DetailBlock({ label, value, accent = false }: { label: string; value: string; accent?: boolean }) {
  return (
    <View style={styles.detailBlock}>
      <Text style={styles.detailLabel}>{label}</Text>
      <Text style={[styles.detailValue, accent && styles.detailAccent]}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: "#F6F4F1" },
  backdrop: { position: "absolute", width: "100%", height: 450, opacity: 0.34 },
  content: { padding: 18, paddingBottom: 30, gap: 16 },
  header: { gap: 5, marginTop: 3 },
  eyebrow: { color: "#A3263B", fontSize: 9, fontWeight: "900", letterSpacing: 1.2 },
  title: { color: "#2C2225", fontSize: 31, lineHeight: 35, fontWeight: "900", letterSpacing: -0.7 },
  subtitle: { color: "#675E62", fontSize: 12, lineHeight: 17, maxWidth: 345 },
  searchShell: { minHeight: 52, flexDirection: "row", alignItems: "center", gap: 10, borderRadius: 18, paddingHorizontal: 14, backgroundColor: "rgba(255,253,250,0.96)", borderWidth: 1, borderColor: "rgba(132,119,120,0.30)" },
  searchIcon: { color: "#A3263B", fontSize: 20 },
  searchInput: { flex: 1, color: "#2C2225", fontSize: 13, paddingVertical: 0 },
  clearText: { color: "#675E62", fontSize: 24, lineHeight: 28 },
  catalogTabs: { flexDirection: "row", alignItems: "center", borderRadius: 18, backgroundColor: "rgba(255,253,250,0.96)", borderWidth: 1, borderColor: "rgba(132,119,120,0.30)", padding: 4 },
  catalogTabText: { flex: 1, textAlign: "center", paddingVertical: 15, color: "#675E62", fontSize: 12, fontWeight: "800" },
  catalogTabActive: { flex: 1, minHeight: 44, justifyContent: "center", alignItems: "center", borderRadius: 14, backgroundColor: "rgba(163,38,59,0.10)" },
  catalogTabActiveText: { color: "#2C2225", fontSize: 12, fontWeight: "800" },
  loadMore: { minHeight: 46, borderRadius: 16, justifyContent: "center", alignItems: "center", backgroundColor: "rgba(163,38,59,0.10)" },
  resultHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginTop: 2 },
  resultLabel: { color: "#A3263B", fontSize: 9, fontWeight: "900", letterSpacing: 1 },
  resultCount: { color: "#766B70", fontSize: 10, fontWeight: "700" },
  list: { gap: 9 },
  personCard: { minHeight: 82, flexDirection: "row", alignItems: "center", gap: 13, borderRadius: 18, paddingHorizontal: 14, paddingVertical: 11, backgroundColor: "rgba(255,253,250,0.96)", borderWidth: 1, borderColor: "rgba(132,119,120,0.30)" },
  pressed: { opacity: 0.72, transform: [{ scale: 0.99 }] },
  profileImage: { width: 50, height: 50, borderRadius: 25, backgroundColor: "#EFE3DA" },
  profileFallback: { width: 50, height: 50, borderRadius: 25, backgroundColor: "#F4E4E3", alignItems: "center", justifyContent: "center" },
  profileInitial: { color: "#A3263B", fontSize: 18, fontWeight: "900" },
  personCopy: { flex: 1, gap: 3 },
  personName: { color: "#2C2225", fontSize: 14, fontWeight: "800" },
  personMeta: { color: "#675E62", fontSize: 10, lineHeight: 14 },
  contact: { color: "#A3263B", fontSize: 10, lineHeight: 14 },
  chevron: { color: "#766B70", fontSize: 24 },
  detailContent: { padding: 18, paddingBottom: 32, gap: 14 },
  backButton: { alignSelf: "flex-start", minHeight: 42, justifyContent: "center" },
  backText: { color: "#A3263B", fontSize: 12, fontWeight: "800" },
  profileHeader: { flexDirection: "row", alignItems: "center", gap: 15, paddingVertical: 7 },
  profileImageLarge: { width: 78, height: 78, borderRadius: 39, backgroundColor: "#EFE3DA" },
  profileFallbackLarge: { width: 78, height: 78, borderRadius: 39, backgroundColor: "#F4E4E3", alignItems: "center", justifyContent: "center" },
  profileInitialLarge: { color: "#A3263B", fontSize: 28, fontWeight: "900" },
  profileCopy: { flex: 1, gap: 4 },
  detailEyebrow: { color: "#A3263B", fontSize: 8, fontWeight: "900", letterSpacing: 1 },
  detailName: { color: "#2C2225", fontSize: 23, lineHeight: 27, fontWeight: "900" },
  detailDesignation: { color: "#675E62", fontSize: 11, lineHeight: 15 },
  detailBlock: { borderRadius: 18, padding: 15, gap: 6, backgroundColor: "rgba(255,253,250,0.96)", borderWidth: 1, borderColor: "rgba(132,119,120,0.30)" },
  detailLabel: { color: "#766B70", fontSize: 8, fontWeight: "900", letterSpacing: 1 },
  detailValue: { color: "#2C2225", fontSize: 12, lineHeight: 18 },
  detailAccent: { color: "#A3263B" },
});

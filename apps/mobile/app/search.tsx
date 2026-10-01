import { useLocalSearchParams } from "expo-router";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  AppState,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import {
  BoundedSearchCache,
  SearchResultCard,
  SearchStateBanner,
  cachedSearch,
  type SearchEntityType,
} from "../src/search";
import {
  deriveContentRuntimeState,
  readConnectivityHint,
} from "../src/runtime/contentState";
import { theme } from "../src/theme";

interface SearchScope {
  readonly id: string;
  readonly label: string;
  readonly entityTypes?: readonly SearchEntityType[];
}

const SEARCH_SCOPES: readonly SearchScope[] = [
  { id: "all", label: "All" },
  {
    id: "academics",
    label: "Academics",
    entityTypes: ["department", "program"],
  },
  { id: "people", label: "People", entityTypes: ["person"] },
  {
    id: "updates",
    label: "Updates",
    entityTypes: ["notice", "event", "news"],
  },
  {
    id: "research",
    label: "Research",
    entityTypes: ["achievement", "publication"],
  },
  { id: "campuses", label: "Campuses", entityTypes: ["campus"] },
  { id: "documents", label: "Documents", entityTypes: ["document"] },
  { id: "pages", label: "Pages", entityTypes: ["generic-page"] },
];

export default function SearchScreen() {
  const params = useLocalSearchParams<{ q?: string }>();
  const initialQuery = typeof params.q === "string" ? params.q : "";
  const [query, setQuery] = useState(initialQuery);
  const [scopeId, setScopeId] = useState("all");
  const [connectivity, setConnectivity] = useState(readConnectivityHint);
  const repository = useMemo(() => createDefaultContentRepository(), []);
  const cacheRef = useRef(new BoundedSearchCache(24));

  useEffect(() => {
    const subscription = AppState.addEventListener("change", () => {
      setConnectivity(readConnectivityHint());
    });
    return () => subscription.remove();
  }, []);

  const scope = SEARCH_SCOPES.find((item) => item.id === scopeId) ?? SEARCH_SCOPES[0];
  const results = useMemo(
    () =>
      cachedSearch(cacheRef.current, repository, query, {
        entityTypes: scope.entityTypes,
        limit: 40,
      }),
    [query, repository, scope.entityTypes]
  );

  const entityCount = repository.getSearchDocuments().length;
  const runtimeState = deriveContentRuntimeState({
    connectivity,
    hasCachedContent: entityCount > 0,
    isLoading: false,
    hasError: false,
  });

  return (
    <SafeAreaView style={styles.safeArea} edges={["left", "right", "bottom"]}>
      <ScrollView
        contentContainerStyle={styles.container}
        keyboardShouldPersistTaps="handled"
      >
        <View style={styles.header}>
          <Text style={styles.eyebrow}>PUBLIC CONTENT SEARCH</Text>
          <Text accessibilityRole="header" style={styles.title}>
            Find public information
          </Text>
          <Text style={styles.description}>
            Search the same typed public-content repository used by the rest of
            the app. No student account data or protected ERP data are searched.
          </Text>
        </View>

        <SearchStateBanner state={runtimeState} />

        <View style={styles.searchPanel}>
          <Text style={styles.fieldLabel}>Search public content</Text>
          <TextInput
            accessibilityLabel="Search public BIT Mesra content"
            autoCapitalize="none"
            autoCorrect={false}
            clearButtonMode="while-editing"
            onChangeText={setQuery}
            placeholder="Try a department, programme, person, notice…"
            placeholderTextColor={theme.colors.textMuted}
            returnKeyType="search"
            style={styles.input}
            value={query}
          />
          <Text style={styles.helper}>
            {entityCount} repository entities available to the current app build.
          </Text>
        </View>

        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.scopeRow}
          accessibilityRole="tablist"
        >
          {SEARCH_SCOPES.map((item) => {
            const selected = item.id === scopeId;
            return (
              <Pressable
                key={item.id}
                accessibilityRole="tab"
                accessibilityState={{ selected }}
                onPress={() => setScopeId(item.id)}
                style={[styles.scopeChip, selected && styles.scopeChipSelected]}
              >
                <Text
                  style={[
                    styles.scopeText,
                    selected && styles.scopeTextSelected,
                  ]}
                >
                  {item.label}
                </Text>
              </Pressable>
            );
          })}
        </ScrollView>

        <View style={styles.resultsHeader}>
          <Text accessibilityRole="header" style={styles.resultsTitle}>
            {query.trim() ? "Search results" : "Start searching"}
          </Text>
          <Text style={styles.resultCount}>
            {query.trim() ? String(results.length) + " matches" : "Type a query"}
          </Text>
        </View>

        {query.trim() && results.length === 0 ? (
          <View style={styles.emptyState}>
            <Text style={styles.emptyTitle}>No matching public content</Text>
            <Text style={styles.emptyBody}>
              Try broader terms or switch the result category. No hidden or
              protected systems are included in this search.
            </Text>
          </View>
        ) : null}

        <View style={styles.resultsList}>
          {results.map((result) => (
            <SearchResultCard key={result.id} result={result} />
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: theme.colors.background },
  container: {
    width: "100%",
    maxWidth: 760,
    alignSelf: "center",
    padding: theme.spacing.lg,
    gap: theme.spacing.lg,
  },
  header: { gap: theme.spacing.sm },
  eyebrow: { ...theme.typography.eyebrow, color: theme.colors.accent },
  title: { ...theme.typography.title, color: theme.colors.heading },
  description: { ...theme.typography.body, color: theme.colors.textMuted },
  searchPanel: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.sm,
  },
  fieldLabel: { ...theme.typography.cardTitle, color: theme.colors.heading },
  input: {
    minHeight: 48,
    borderColor: theme.colors.borderStrong,
    borderWidth: 1,
    borderRadius: theme.radii.md,
    paddingHorizontal: theme.spacing.md,
    color: theme.colors.text,
    backgroundColor: theme.colors.surface,
    ...theme.typography.body,
  },
  helper: { ...theme.typography.caption, color: theme.colors.textMuted },
  scopeRow: { gap: theme.spacing.sm, paddingRight: theme.spacing.lg },
  scopeChip: {
    minHeight: 44,
    justifyContent: "center",
    borderColor: theme.colors.borderStrong,
    borderWidth: 1,
    borderRadius: theme.radii.pill,
    paddingHorizontal: theme.spacing.md,
    backgroundColor: theme.colors.surface,
  },
  scopeChipSelected: {
    backgroundColor: theme.colors.accent,
    borderColor: theme.colors.accent,
  },
  scopeText: { ...theme.typography.caption, color: theme.colors.text },
  scopeTextSelected: { color: theme.colors.accentContrast, fontWeight: "700" },
  resultsHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "baseline",
    gap: theme.spacing.sm,
  },
  resultsTitle: { ...theme.typography.subtitle, color: theme.colors.heading },
  resultCount: { ...theme.typography.caption, color: theme.colors.textMuted },
  resultsList: { gap: theme.spacing.md },
  emptyState: {
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.lg,
    backgroundColor: theme.colors.surfaceMuted,
    gap: theme.spacing.sm,
  },
  emptyTitle: { ...theme.typography.cardTitle, color: theme.colors.heading },
  emptyBody: { ...theme.typography.body, color: theme.colors.textMuted },
});

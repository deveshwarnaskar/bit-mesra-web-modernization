import { type Href, Link } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { PUBLIC_ROUTES } from "../src/navigation/publicRoutes";
import { theme } from "../src/theme";

const PROTOTYPE_LABEL = "UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE";

export default function HomeScreen() {
  return (
    <SafeAreaView style={styles.safeArea} edges={["top", "left", "right", "bottom"]}>
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        {/* Hero Card */}
        <View
          style={styles.heroCard}
          accessible
          accessibilityLabel="BIT Mesra modernization prototype overview"
        >
          <Text style={styles.eyebrow}>{PROTOTYPE_LABEL}</Text>
          <Text accessibilityRole="header" style={styles.title}>
            BIT Mesra modernization
          </Text>
          <Text style={styles.body}>
            Mobile application navigation prototype. Public institutional content
            will be supplied through reviewed shared contracts; no private student or staff systems are included.
          </Text>
          <View
            style={styles.statusBadge}
            accessible
            accessibilityLabel="Prototype status: navigation shell ready"
          >
            <Text style={styles.statusText}>Navigation shell ready</Text>
          </View>
        </View>

        {/* Navigation Section */}
        <View style={styles.navSection}>
          <Text accessibilityRole="header" style={styles.sectionTitle}>
            Public Route Shells
          </Text>
          <Text style={styles.sectionSubtitle}>
            Select a pathway to explore planned public information routes.
          </Text>

          <View style={styles.routeGrid}>
            {PUBLIC_ROUTES.map((route) => (
              <Link
                key={route.path}
                href={route.path as Href}
                asChild
                accessibilityRole="link"
              >
                <Pressable
                  accessibilityRole="link"
                  accessibilityLabel={`${route.label} route: ${route.description}`}
                  style={({ pressed }) => [
                    styles.routeCard,
                    pressed && styles.routeCardPressed,
                  ]}
                >
                  <View style={styles.routeCardHeader}>
                    {route.eyebrow && (
                      <Text style={styles.routeEyebrow}>
                        {route.eyebrow.toUpperCase()}
                      </Text>
                    )}
                    <Text aria-hidden={true} style={styles.routeArrow}>
                      →
                    </Text>
                  </View>
                  <Text style={styles.routeTitle}>{route.label}</Text>
                  <Text style={styles.routeDescription}>
                    {route.description}
                  </Text>
                </Pressable>
              </Link>
            ))}
          </View>
        </View>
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
    paddingVertical: theme.spacing.xl,
    gap: theme.spacing.xl,
    maxWidth: 640,
    width: "100%",
    alignSelf: "center",
  },
  heroCard: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.xl,
    padding: theme.spacing.lg,
    gap: theme.spacing.md,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.colors.accent,
  },
  title: {
    ...theme.typography.title,
    color: theme.colors.heading,
  },
  body: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
  },
  statusBadge: {
    alignSelf: "flex-start",
    borderRadius: theme.radii.pill,
    backgroundColor: theme.colors.statusReadyBg,
    paddingHorizontal: theme.spacing.md,
    paddingVertical: 6,
    minHeight: 32,
    justifyContent: "center",
  },
  statusText: {
    ...theme.typography.caption,
    color: theme.colors.statusReadyText,
    fontWeight: "600",
  },
  navSection: {
    gap: theme.spacing.sm,
  },
  sectionTitle: {
    ...theme.typography.subtitle,
    color: theme.colors.heading,
  },
  sectionSubtitle: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
    marginBottom: theme.spacing.sm,
  },
  routeGrid: {
    gap: theme.spacing.md,
  },
  routeCard: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    minHeight: 88,
    justifyContent: "center",
    gap: 4,
  },
  routeCardPressed: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.borderStrong,
  },
  routeCardHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  routeEyebrow: {
    ...theme.typography.eyebrow,
    color: theme.colors.textMuted,
    fontSize: 11,
  },
  routeArrow: {
    fontSize: 16,
    color: theme.colors.accent,
    fontWeight: "700",
  },
  routeTitle: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
  },
  routeDescription: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
});

import { type Href, Link } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import { ErpCard } from "../src/home/ErpCard";
import { HomeSection } from "../src/home/HomeSection";
import { createHomeViewModel } from "../src/home/homeModel";
import { QuickLinks } from "../src/home/QuickLinks";
import { SpotlightCard } from "../src/home/SpotlightCard";
import { TrustStrip } from "../src/home/TrustStrip";
import { PUBLIC_ROUTES } from "../src/navigation/publicRoutes";
import { theme } from "../src/theme";

const PROTOTYPE_LABEL = "UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE";

export default function HomeScreen() {
  const repository = createDefaultContentRepository();
  const viewModel = createHomeViewModel(repository);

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
            BIT Mesra public information
          </Text>
          <Text style={styles.body}>
            Mobile application navigation prototype. Public institutional content is
            backed by the reviewed normalized BIT Mesra public snapshot. No private student or staff systems are included in this prototype; protected and private systems remain external handoffs.
          </Text>
          <View
            style={styles.statusBadge}
            accessible
            accessibilityLabel="Prototype status: real public snapshot connected"
          >
            <Text style={styles.statusText}>Real public snapshot connected</Text>
          </View>
        </View>

        {/* Prominent Official ERP Handoff */}
        <ErpCard />

        {/* Explore Public Information Quick Actions */}
        <HomeSection
          eyebrow="NAVIGATION"
          title="Explore public information"
          subtitle="Direct pathways to institutional resources and public routes."
        >
          <QuickLinks />
        </HomeSection>

        {/* Source-backed Featured Content Sections */}
        {(viewModel.featuredDepartment || viewModel.featuredProgram) && (
          <HomeSection
            eyebrow="ACADEMICS"
            title="Explore academics"
            subtitle="Featured academic department and degree program spotlight."
          >
            {viewModel.featuredDepartment && (
              <SpotlightCard
                eyebrow="DEPARTMENT SPOTLIGHT"
                title={viewModel.featuredDepartment.title}
                summary={viewModel.featuredDepartment.summary}
                badge={viewModel.featuredDepartment.code}
                routePath="/academics"
                routeLabel="Explore academics"
              />
            )}
            {viewModel.featuredProgram && (
              <SpotlightCard
                eyebrow="PROGRAM SPOTLIGHT"
                title={viewModel.featuredProgram.title}
                summary={viewModel.featuredProgram.summary}
                badge={
                  viewModel.featuredProgram.degreeLevel
                    ? viewModel.featuredProgram.degreeLevel.toUpperCase()
                    : undefined
                }
                routePath="/academics"
                routeLabel="View academic programs"
              />
            )}
          </HomeSection>
        )}

        {/* Notice Spotlight */}
        {viewModel.latestNotice && (
          <HomeSection
            eyebrow="ANNOUNCEMENTS"
            title="Latest notices"
            subtitle="Official administrative circulars and public announcements."
          >
            <SpotlightCard
              eyebrow="FEATURED NOTICE"
              title={viewModel.latestNotice.title}
              summary={viewModel.latestNotice.summary}
              badge={
                viewModel.latestNotice.noticeNumber ||
                viewModel.latestNotice.sourceDateLabel
              }
              routePath="/notices"
              routeLabel="View all notices"
            />
          </HomeSection>
        )}

        {/* News & Events Spotlight */}
        {(viewModel.featuredNews || viewModel.featuredEvent) && (
          <HomeSection
            eyebrow="HAPPENINGS"
            title="News & events"
            subtitle="Campus highlights, academic events, and press updates."
          >
            {viewModel.featuredNews && (
              <SpotlightCard
                eyebrow="NEWS"
                title={viewModel.featuredNews.title}
                summary={viewModel.featuredNews.summary}
                routePath="/news-events"
                routeLabel="Read news & events"
              />
            )}
            {viewModel.featuredEvent && (
              <SpotlightCard
                eyebrow="EVENT"
                title={viewModel.featuredEvent.title}
                summary={viewModel.featuredEvent.summary}
                badge={
                  viewModel.featuredEvent.locationLabel ||
                  viewModel.featuredEvent.startsAt
                }
                routePath="/news-events"
                routeLabel="View events"
              />
            )}
          </HomeSection>
        )}

        {/* Research Spotlight */}
        {(viewModel.featuredAchievement || viewModel.featuredPublication) && (
          <HomeSection
            eyebrow="RESEARCH & IMPACT"
            title="Featured public content"
            subtitle="Institutional achievements and research publications."
          >
            {viewModel.featuredAchievement && (
              <SpotlightCard
                eyebrow="ACHIEVEMENT"
                title={viewModel.featuredAchievement.title}
                summary={viewModel.featuredAchievement.summary}
                badge={viewModel.featuredAchievement.sourceDateLabel}
                routePath="/search"
                routeLabel="Explore research"
              />
            )}
            {viewModel.featuredPublication && (
              <SpotlightCard
                eyebrow="PUBLICATION"
                title={viewModel.featuredPublication.title}
                summary={
                  viewModel.featuredPublication.summary ||
                  viewModel.featuredPublication.citationText
                }
                routePath="/search"
                routeLabel="View publications"
              />
            )}
          </HomeSection>
        )}

        {/* Campus & Location Spotlight */}
        {(viewModel.featuredCampus || viewModel.featuredPerson) && (
          <HomeSection
            eyebrow="CAMPUSES & DIRECTORY"
            title="Locations & directory"
            subtitle="BIT Mesra campus centers and directory lookup."
          >
            {viewModel.featuredCampus && (
              <SpotlightCard
                eyebrow="CAMPUS"
                title={viewModel.featuredCampus.title}
                summary={viewModel.featuredCampus.summary}
                badge={viewModel.featuredCampus.code}
                routePath="/campuses"
                routeLabel="View campuses"
              />
            )}
            {viewModel.featuredPerson && (
              <SpotlightCard
                eyebrow="FACULTY & STAFF"
                title={viewModel.featuredPerson.title}
                summary={viewModel.featuredPerson.summary}
                badge={viewModel.featuredPerson.designation}
                routePath="/directory"
                routeLabel="Open directory"
              />
            )}
          </HomeSection>
        )}

        {/* Provenance & Trust Strip */}
        <TrustStrip
          schemaVersion={viewModel.schemaVersion}
          snapshotVersion={viewModel.snapshotVersion}
          generatedAt={viewModel.snapshotGeneratedAt}
        />

        {/* Full Public Route Directory */}
        <HomeSection
          eyebrow="DIRECTORY"
          title="All public sections"
          subtitle="Complete registry of public navigation route shells."
        >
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
        </HomeSection>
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
  routeGrid: {
    gap: theme.spacing.md,
  },
  routeCard: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    minHeight: 80,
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

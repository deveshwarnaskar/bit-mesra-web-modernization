import { type Href, Link } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { createDefaultContentRepository } from "../src/content/realSnapshotRepository";
import { CinematicHero } from "../src/home/CinematicHero";
import { ErpCard } from "../src/home/ErpCard";
import { HomeSection } from "../src/home/HomeSection";
import { createHomeViewModel } from "../src/home/homeModel";
import { QuickLinks } from "../src/home/QuickLinks";
import { SpotlightCard } from "../src/home/SpotlightCard";
import { StoryRail } from "../src/home/StoryRail";
import { TechVisionSection } from "../src/home/TechVisionSection";
import { TrustStrip } from "../src/home/TrustStrip";
import { PUBLIC_ROUTES } from "../src/navigation/publicRoutes";
import { theme } from "../src/theme";

const PROTOTYPE_LABEL = "UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE";

export default function HomeScreen() {
  const repository = createDefaultContentRepository();
  const viewModel = createHomeViewModel(repository);

  return (
    <SafeAreaView
      style={styles.safeArea}
      edges={["top", "left", "right", "bottom"]}
    >
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <CinematicHero prototypeLabel={PROTOTYPE_LABEL} />

        <View style={styles.contentColumn}>
          <StoryRail />

          <TechVisionSection />

          <HomeSection
            eyebrow="QUICK ACCESS"
            title="Find what you need without hunting."
            subtitle="The visual system can be ambitious while the navigation remains direct."
          >
            <QuickLinks />
          </HomeSection>

          <ErpCard />

          {(viewModel.featuredDepartment || viewModel.featuredProgram) ? (
            <HomeSection
              eyebrow="ACADEMICS"
              title="Academic paths, with less friction."
              subtitle="Source-backed department and degree-program spotlights from the reviewed public snapshot."
            >
              {viewModel.featuredDepartment ? (
                <SpotlightCard
                  eyebrow="DEPARTMENT SPOTLIGHT"
                  title={viewModel.featuredDepartment.title}
                  summary={viewModel.featuredDepartment.summary}
                  badge={viewModel.featuredDepartment.code}
                  routePath="/academics"
                  routeLabel="Explore academics"
                />
              ) : null}
              {viewModel.featuredProgram ? (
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
              ) : null}
            </HomeSection>
          ) : null}

          {(viewModel.featuredAchievement || viewModel.featuredPublication) ? (
            <HomeSection
              eyebrow="RESEARCH & IMPACT"
              title="Research deserves a stronger stage."
              subtitle="Public achievements and publications remain tied to the normalized institutional snapshot."
            >
              {viewModel.featuredAchievement ? (
                <SpotlightCard
                  eyebrow="ACHIEVEMENT"
                  title={viewModel.featuredAchievement.title}
                  summary={viewModel.featuredAchievement.summary}
                  badge={viewModel.featuredAchievement.sourceDateLabel}
                  routePath="/research"
                  routeLabel="Explore research"
                />
              ) : null}
              {viewModel.featuredPublication ? (
                <SpotlightCard
                  eyebrow="PUBLICATION"
                  title={viewModel.featuredPublication.title}
                  summary={
                    viewModel.featuredPublication.summary ||
                    viewModel.featuredPublication.citationText
                  }
                  routePath="/research"
                  routeLabel="View publications"
                />
              ) : null}
            </HomeSection>
          ) : null}

          {viewModel.latestNotice ? (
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
          ) : null}

          {(viewModel.featuredNews || viewModel.featuredEvent) ? (
            <HomeSection
              eyebrow="HAPPENINGS"
              title="News & events"
              subtitle="Campus highlights, academic events and public updates."
            >
              {viewModel.featuredNews ? (
                <SpotlightCard
                  eyebrow="NEWS"
                  title={viewModel.featuredNews.title}
                  summary={viewModel.featuredNews.summary}
                  routePath="/news-events"
                  routeLabel="Read news & events"
                />
              ) : null}
              {viewModel.featuredEvent ? (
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
              ) : null}
            </HomeSection>
          ) : null}

          {(viewModel.featuredCampus || viewModel.featuredPerson) ? (
            <HomeSection
              eyebrow="CAMPUS & PEOPLE"
              title="Move from place to people."
              subtitle="Campus centers and public directory surfaces remain easy to reach."
            >
              {viewModel.featuredCampus ? (
                <SpotlightCard
                  eyebrow="CAMPUS"
                  title={viewModel.featuredCampus.title}
                  summary={viewModel.featuredCampus.summary}
                  badge={viewModel.featuredCampus.code}
                  routePath="/campuses"
                  routeLabel="View campuses"
                />
              ) : null}
              {viewModel.featuredPerson ? (
                <SpotlightCard
                  eyebrow="FACULTY & STAFF"
                  title={viewModel.featuredPerson.title}
                  summary={viewModel.featuredPerson.summary}
                  badge={viewModel.featuredPerson.designation}
                  routePath="/directory"
                  routeLabel="Open directory"
                />
              ) : null}
            </HomeSection>
          ) : null}

          <TrustStrip
            schemaVersion={viewModel.schemaVersion}
            snapshotVersion={viewModel.snapshotVersion}
            generatedAt={viewModel.snapshotGeneratedAt}
          />

          <View style={styles.boundaryNote}>
            <View style={styles.boundaryDot} />
            <Text style={styles.boundaryText}>
              No private student or staff systems are included; protected and private systems remain external.
            </Text>
          </View>

          <HomeSection
            eyebrow="FULL DIRECTORY"
            title="Every public section."
            subtitle="The complete route registry remains visible instead of being hidden behind experimental interaction."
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
                    accessibilityLabel={
                      route.label + " route: " + route.description
                    }
                    style={({ pressed }) => [
                      styles.routeCard,
                      pressed && styles.routeCardPressed,
                    ]}
                  >
                    <View style={styles.routeCardHeader}>
                      <Text style={styles.routeEyebrow}>
                        {(route.eyebrow || "PUBLIC").toUpperCase()}
                      </Text>
                      <Text aria-hidden={true} style={styles.routeArrow}>
                        ↗
                      </Text>
                    </View>
                    <Text style={styles.routeTitle}>{route.label}</Text>
                    <Text style={styles.routeDescription} numberOfLines={2}>
                      {route.description}
                    </Text>
                  </Pressable>
                </Link>
              ))}
            </View>
          </HomeSection>
        </View>
      </ScrollView>
      <StatusBar style="light" />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: theme.home.canvas,
  },
  scrollContent: {
    backgroundColor: theme.home.canvas,
    paddingBottom: theme.spacing.xxl,
  },
  contentColumn: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: theme.spacing.lg,
    paddingTop: theme.spacing.xl,
    gap: 52,
  },
  boundaryNote: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    borderRadius: theme.radii.lg,
    paddingHorizontal: theme.spacing.md,
    paddingVertical: 12,
    backgroundColor: "rgba(16, 29, 54, 0.56)",
    borderWidth: 1,
    borderColor: theme.home.hairline,
  },
  boundaryDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
    marginTop: 6,
    backgroundColor: theme.home.success,
  },
  boundaryText: {
    ...theme.typography.caption,
    flex: 1,
    color: theme.home.textMuted,
  },
  routeGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: theme.spacing.md,
  },
  routeCard: {
    flexGrow: 1,
    flexBasis: "46%",
    minWidth: 150,
    minHeight: 136,
    backgroundColor: theme.home.panel,
    borderColor: theme.home.hairline,
    borderWidth: 1,
    borderRadius: theme.radii.xl,
    padding: theme.spacing.md,
    justifyContent: "space-between",
    gap: 6,
  },
  routeCardPressed: {
    opacity: 0.78,
    transform: [{ scale: 0.985 }],
  },
  routeCardHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  routeEyebrow: {
    ...theme.typography.eyebrow,
    color: theme.home.textMuted,
    fontSize: 9,
  },
  routeArrow: {
    fontSize: 17,
    color: theme.home.cyan,
    fontWeight: "700",
  },
  routeTitle: {
    ...theme.typography.cardTitle,
    color: theme.home.text,
  },
  routeDescription: {
    ...theme.typography.caption,
    color: theme.home.textMuted,
  },
});

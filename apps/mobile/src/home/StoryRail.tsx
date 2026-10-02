import { type Href, Link } from "expo-router";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

const STORY_ITEMS = [
  {
    index: "01",
    label: "Campus",
    eyebrow: "PLACE",
    description: "Explore campus locations and public facilities.",
    path: "/campuses",
    accent: theme.home.cyan,
  },
  {
    index: "02",
    label: "Academics",
    eyebrow: "LEARN",
    description: "Move quickly into departments, programs and academic information.",
    path: "/academics",
    accent: theme.home.electricBright,
  },
  {
    index: "03",
    label: "Innovation",
    eyebrow: "DISCOVER",
    description: "Enter research, publications and public innovation surfaces.",
    path: "/research",
    accent: theme.home.warm,
  },
  {
    index: "04",
    label: "Student Life",
    eyebrow: "BELONG",
    description: "Find public campus-life resources without burying navigation.",
    path: "/campus-life",
    accent: theme.home.success,
  },
] as const;

export function StoryRail() {
  return (
    <View style={styles.container}>
      <View style={styles.headingRow}>
        <View style={styles.headingCopy}>
          <Text style={styles.eyebrow}>EXPLORE THE INSTITUTE</Text>
          <Text accessibilityRole="header" style={styles.heading}>
            One story. Four paths.
          </Text>
        </View>
        <Text style={styles.hint}>SWIPE →</Text>
      </View>

      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        decelerationRate="fast"
        snapToInterval={226}
        contentContainerStyle={styles.rail}
      >
        {STORY_ITEMS.map((item) => (
          <Link
            key={item.path}
            href={item.path as Href}
            asChild
            accessibilityRole="link"
          >
            <Pressable
              accessibilityRole="link"
              accessibilityLabel={item.label + ": " + item.description}
              style={({ pressed }) => [
                styles.card,
                pressed && styles.cardPressed,
              ]}
            >
              <View
                style={[styles.accentBar, { backgroundColor: item.accent }]}
              />
              <View style={styles.cardTop}>
                <Text style={styles.index}>{item.index}</Text>
                <Text style={styles.cardEyebrow}>{item.eyebrow}</Text>
              </View>
              <View style={styles.cardBody}>
                <Text style={styles.title}>{item.label}</Text>
                <Text style={styles.description} numberOfLines={2}>{item.description}</Text>
              </View>
              <Text aria-hidden={true} style={styles.arrow}>
                ↗
              </Text>
            </Pressable>
          </Link>
        ))}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: theme.spacing.md,
  },
  headingRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-end",
    gap: theme.spacing.md,
  },
  headingCopy: {
    flex: 1,
    gap: 4,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.home.cyan,
    fontSize: 10,
  },
  heading: {
    ...theme.typography.title,
    color: theme.home.text,
    fontSize: 26,
    lineHeight: 31,
  },
  hint: {
    ...theme.typography.eyebrow,
    color: theme.home.textMuted,
    fontSize: 9,
  },
  rail: {
    gap: theme.spacing.md,
    paddingRight: theme.spacing.lg,
  },
  card: {
    width: 210,
    minHeight: 176,
    borderRadius: theme.radii.xxl,
    backgroundColor: theme.home.panel,
    borderWidth: 1,
    borderColor: theme.home.hairline,
    padding: theme.spacing.md,
    overflow: "hidden",
    justifyContent: "space-between",
  },
  cardPressed: {
    opacity: 0.8,
    transform: [{ scale: 0.99 }],
  },
  accentBar: {
    position: "absolute",
    left: 0,
    top: 0,
    bottom: 0,
    width: 3,
  },
  cardTop: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  index: {
    fontSize: 24,
    lineHeight: 27,
    fontWeight: "800",
    color: "rgba(248,251,255,0.14)",
  },
  cardEyebrow: {
    ...theme.typography.eyebrow,
    color: theme.home.textMuted,
    fontSize: 10,
  },
  cardBody: {
    gap: theme.spacing.sm,
  },
  title: {
    ...theme.typography.title,
    color: theme.home.text,
    fontSize: 22,
    lineHeight: 26,
  },
  description: {
    ...theme.typography.body,
    color: theme.home.textMuted,
  },
  arrow: {
    alignSelf: "flex-end",
    fontSize: 24,
    color: theme.home.text,
  },
});

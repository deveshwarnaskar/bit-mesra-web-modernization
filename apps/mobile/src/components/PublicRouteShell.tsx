import { Link } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { theme } from "../theme";

export interface PublicRouteShellProps {
  readonly title: string;
  readonly eyebrow?: string;
  readonly description: string;
  readonly nextStepNote?: string;
}

export function PublicRouteShell({
  title,
  eyebrow = "Prototype Route Shell",
  description,
  nextStepNote,
}: PublicRouteShellProps) {
  return (
    <SafeAreaView style={styles.safeArea} edges={["left", "right", "bottom"]}>
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
      >
        <View
          style={styles.card}
          accessible
          accessibilityLabel={`${eyebrow}: ${title}`}
        >
          {eyebrow && <Text style={styles.eyebrow}>{eyebrow.toUpperCase()}</Text>}
          <Text accessibilityRole="header" style={styles.title}>
            {title}
          </Text>
          <Text style={styles.description}>{description}</Text>

          <View style={styles.statusBox} accessible accessibilityLabel="Content integration status">
            <Text style={styles.statusHeading}>Content Integration Status</Text>
            <Text style={styles.statusBody}>
              Prototype route shell for future public institutional content.
              Verified source content will be integrated through reviewed contracts
              in upcoming milestones. No private student or staff systems are
              included.
            </Text>
          </View>

          {nextStepNote && (
            <View style={styles.noteBox}>
              <Text style={styles.noteText}>{nextStepNote}</Text>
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
    flexGrow: 1,
    paddingHorizontal: theme.spacing.lg,
    paddingVertical: theme.spacing.lg,
  },
  card: {
    width: "100%",
    maxWidth: 640,
    alignSelf: "center",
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
  description: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
  },
  statusBox: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.md,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
    marginTop: theme.spacing.sm,
  },
  statusHeading: {
    ...theme.typography.caption,
    fontWeight: "700",
    color: theme.colors.heading,
    textTransform: "uppercase",
    letterSpacing: 0.8,
  },
  statusBody: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
    lineHeight: 20,
  },
  noteBox: {
    backgroundColor: theme.colors.statusNoticeBg,
    borderRadius: theme.radii.md,
    padding: theme.spacing.md,
  },
  noteText: {
    ...theme.typography.caption,
    color: theme.colors.statusNoticeText,
    fontWeight: "500",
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

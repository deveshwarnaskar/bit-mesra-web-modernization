import { Link, Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { theme } from "../src/theme";

export default function NotFoundScreen() {
  return (
    <>
      <Stack.Screen options={{ title: "Page Not Found" }} />
      <SafeAreaView style={styles.safeArea} edges={["left", "right", "bottom"]}>
        <View style={styles.container}>
          <View
            style={styles.card}
            accessible
            accessibilityLabel="Screen not found notice"
          >
            <Text style={styles.eyebrow}>NAVIGATION NOTICE</Text>
            <Text accessibilityRole="header" style={styles.title}>
              Page Not Found
            </Text>
            <Text style={styles.description}>
              The requested screen does not exist in this public navigation prototype.
            </Text>

            <Link href="/" asChild accessibilityRole="link">
              <Pressable
                accessibilityRole="link"
                accessibilityLabel="Return to home screen"
                style={styles.homeButton}
              >
                <Text style={styles.homeButtonText}>Return to Home</Text>
              </Pressable>
            </Link>
          </View>
        </View>
        <StatusBar style="dark" />
      </SafeAreaView>
    </>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: theme.colors.background,
  },
  container: {
    flex: 1,
    justifyContent: "center",
    paddingHorizontal: theme.spacing.lg,
    paddingVertical: theme.spacing.xl,
  },
  card: {
    width: "100%",
    maxWidth: 640,
    alignSelf: "center",
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.xl,
    padding: theme.spacing.xl,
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
  homeButton: {
    minHeight: 44,
    justifyContent: "center",
    alignItems: "center",
    borderRadius: theme.radii.md,
    backgroundColor: theme.colors.accent,
    paddingHorizontal: theme.spacing.md,
    paddingVertical: theme.spacing.sm,
    marginTop: theme.spacing.sm,
  },
  homeButtonText: {
    ...theme.typography.body,
    fontWeight: "600",
    color: theme.colors.accentContrast,
  },
});

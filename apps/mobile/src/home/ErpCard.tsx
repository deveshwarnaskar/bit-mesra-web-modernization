import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { openOfficialErp } from "../config/externalLinks";
import { theme } from "../theme";

export function ErpCard() {
  const [opening, setOpening] = useState(false);
  const [handoffFailed, setHandoffFailed] = useState(false);

  const openErp = async () => {
    if (opening) return;

    setOpening(true);
    setHandoffFailed(false);
    const opened = await openOfficialErp();
    setOpening(false);
    if (!opened) setHandoffFailed(true);
  };

  return (
    <View style={styles.card}>
      <Text style={styles.eyebrow}>STUDENT SERVICES</Text>
      <Text accessibilityRole="header" style={styles.title}>
        Student Login / ERP
      </Text>
      <Text style={styles.description}>
        Open the official BIT Mesra ERP portal in your device browser for
        student services. Sign-in remains on the official external system.
      </Text>
      <Pressable
        accessibilityRole="link"
        accessibilityLabel="Student Login / ERP: Open the official BIT Mesra ERP portal in your browser (opens external website)"
        accessibilityState={{ disabled: opening, busy: opening }}
        disabled={opening}
        onPress={() => {
          void openErp();
        }}
        style={({ pressed }) => [
          styles.button,
          pressed && styles.buttonPressed,
          opening && styles.buttonDisabled,
        ]}
      >
        <Text style={styles.buttonText}>
          {opening ? "Opening official ERP…" : "Open official ERP portal ↗"}
        </Text>
      </Pressable>
      {handoffFailed ? (
        <Text
          accessibilityLiveRegion="assertive"
          accessibilityRole="alert"
          style={styles.errorText}
        >
          The official ERP portal could not be opened. Check your connection
          or try again.
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.accent,
    borderWidth: 1.5,
    borderRadius: theme.radii.xl,
    padding: theme.spacing.lg,
    gap: theme.spacing.sm,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.colors.accent,
  },
  title: {
    ...theme.typography.title,
    fontSize: 22,
    lineHeight: 28,
    color: theme.colors.heading,
  },
  description: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
  },
  button: {
    backgroundColor: theme.colors.accent,
    borderRadius: theme.radii.md,
    paddingVertical: theme.spacing.md,
    paddingHorizontal: theme.spacing.lg,
    minHeight: 48,
    alignItems: "center",
    justifyContent: "center",
    marginTop: theme.spacing.xs,
  },
  buttonPressed: {
    backgroundColor: theme.colors.accentHover,
  },
  buttonDisabled: {
    opacity: 0.68,
  },
  buttonText: {
    ...theme.typography.cardTitle,
    color: theme.colors.accentContrast,
    fontWeight: "700",
  },
  errorText: {
    ...theme.typography.caption,
    color: theme.colors.statusErrorText,
    fontWeight: "600",
  },
});

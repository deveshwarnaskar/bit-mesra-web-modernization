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
      <View style={styles.glow} aria-hidden={true} />
      <View style={styles.headerRow}>
        <View style={styles.signal}>
          <View style={styles.signalDot} />
          <Text style={styles.signalText}>OFFICIAL EXTERNAL HANDOFF</Text>
        </View>
        <Text aria-hidden={true} style={styles.externalMark}>
          ↗
        </Text>
      </View>

      <View style={styles.copy}>
        <Text style={styles.eyebrow}>STUDENT SERVICES</Text>
        <Text accessibilityRole="header" style={styles.title}>
          Student Login / ERP
        </Text>
        <Text style={styles.description}>
          Open the official BIT Mesra ERP portal in your device browser for
          student services. Sign-in remains on the official external system.
        </Text>
      </View>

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
          {opening ? "Opening official ERP…" : "Open official ERP portal"}
        </Text>
        <Text aria-hidden={true} style={styles.buttonArrow}>
          ↗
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
    backgroundColor: theme.home.panelElevated,
    borderColor: "rgba(56,215,255,0.34)",
    borderWidth: 1,
    borderRadius: theme.radii.xxl,
    padding: theme.spacing.lg,
    gap: theme.spacing.lg,
    overflow: "hidden",
  },
  glow: {
    position: "absolute",
    width: 220,
    height: 220,
    borderRadius: 110,
    backgroundColor: theme.home.cyanSoft,
    right: -90,
    top: -110,
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  signal: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  signalDot: {
    width: 7,
    height: 7,
    borderRadius: 4,
    backgroundColor: theme.home.success,
  },
  signalText: {
    ...theme.typography.eyebrow,
    color: theme.home.textMuted,
    fontSize: 8,
    letterSpacing: 0.9,
  },
  externalMark: {
    color: theme.home.cyan,
    fontSize: 20,
  },
  copy: {
    gap: 6,
    maxWidth: 560,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.home.cyan,
    fontSize: 10,
  },
  title: {
    ...theme.typography.title,
    fontSize: 26,
    lineHeight: 31,
    color: theme.home.text,
  },
  description: {
    ...theme.typography.body,
    color: theme.home.textMuted,
  },
  button: {
    backgroundColor: theme.home.text,
    borderRadius: theme.radii.pill,
    paddingVertical: 14,
    paddingHorizontal: theme.spacing.lg,
    minHeight: 48,
    alignSelf: "flex-start",
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 10,
  },
  buttonPressed: {
    opacity: 0.78,
    transform: [{ scale: 0.985 }],
  },
  buttonDisabled: {
    opacity: 0.58,
  },
  buttonText: {
    ...theme.typography.cardTitle,
    color: theme.home.canvas,
    fontWeight: "700",
  },
  buttonArrow: {
    color: theme.home.electric,
    fontSize: 18,
    fontWeight: "800",
  },
  errorText: {
    ...theme.typography.caption,
    color: "#ffb4b4",
    fontWeight: "600",
  },
});

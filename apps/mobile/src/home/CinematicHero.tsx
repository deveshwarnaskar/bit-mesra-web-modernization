import { type Href, Link } from "expo-router";
import { useEffect, useRef, useState } from "react";
import {
  AccessibilityInfo,
  Animated,
  Pressable,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { openOfficialErp } from "../config/externalLinks";
import { theme } from "../theme";

interface CinematicHeroProps {
  readonly prototypeLabel: string;
}

export function CinematicHero({ prototypeLabel }: CinematicHeroProps) {
  const pulse = useRef(new Animated.Value(0)).current;
  const [openingErp, setOpeningErp] = useState(false);
  const [erpFailed, setErpFailed] = useState(false);

  useEffect(() => {
    let mounted = true;
    let loop: Animated.CompositeAnimation | undefined;

    void AccessibilityInfo.isReduceMotionEnabled().then((reducedMotion) => {
      if (!mounted || reducedMotion) return;
      loop = Animated.loop(
        Animated.sequence([
          Animated.timing(pulse, {
            toValue: 1,
            duration: 2400,
            useNativeDriver: true,
          }),
          Animated.timing(pulse, {
            toValue: 0,
            duration: 2400,
            useNativeDriver: true,
          }),
        ]),
      );
      loop.start();
    });

    return () => {
      mounted = false;
      loop?.stop();
    };
  }, [pulse]);

  const openErp = async () => {
    if (openingErp) return;
    setOpeningErp(true);
    setErpFailed(false);
    const opened = await openOfficialErp();
    setOpeningErp(false);
    if (!opened) setErpFailed(true);
  };

  const glowOpacity = pulse.interpolate({
    inputRange: [0, 1],
    outputRange: [0.36, 0.88],
  });
  const glowScale = pulse.interpolate({
    inputRange: [0, 1],
    outputRange: [0.96, 1.08],
  });

  return (
    <View
      style={styles.hero}
      accessible
      accessibilityLabel="BIT Mesra cinematic home introduction"
    >
      <View style={styles.mediaStage} aria-hidden={true}>
        <Animated.View
          style={[
            styles.orbitGlow,
            {
              opacity: glowOpacity,
              transform: [{ scale: glowScale }],
            },
          ]}
        />
        <View style={styles.gridLineA} />
        <View style={styles.gridLineB} />
        <View style={styles.horizon} />
        <View style={styles.mediaGate}>
          <Text style={styles.mediaGateText}>
            DRONE HERO · OWNER MEDIA REVIEW PENDING
          </Text>
        </View>
      </View>

      <View style={styles.content}>
        <View style={styles.prototypeChip}>
          <View style={styles.prototypeDot} />
          <Text style={styles.prototypeText}>{prototypeLabel}</Text>
        </View>

        <View style={styles.titleBlock}>
          <Text style={styles.kicker}>MESRA · RANCHI</Text>
          <Text accessibilityRole="header" style={styles.title}>
            Birla Institute{"\n"}of Technology
          </Text>
          <Text style={styles.subtitle}>
            A cinematic digital gateway to academics, research, campus life and
            student access.
          </Text>
        </View>

        <View style={styles.actionRow}>
          <Link href={"/academics" as Href} asChild accessibilityRole="link">
            <Pressable
              accessibilityRole="link"
              accessibilityLabel="Explore BIT Mesra academics"
              style={({ pressed }) => [
                styles.primaryAction,
                pressed && styles.actionPressed,
              ]}
            >
              <Text style={styles.primaryActionText}>Explore BIT</Text>
              <Text aria-hidden={true} style={styles.actionArrow}>
                ↗
              </Text>
            </Pressable>
          </Link>

          <Pressable
            accessibilityRole="link"
            accessibilityLabel="Student Login / ERP: open official BIT Mesra ERP portal"
            accessibilityState={{ disabled: openingErp, busy: openingErp }}
            disabled={openingErp}
            onPress={() => {
              void openErp();
            }}
            style={({ pressed }) => [
              styles.secondaryAction,
              pressed && styles.actionPressed,
              openingErp && styles.actionDisabled,
            ]}
          >
            <Text style={styles.secondaryActionText}>
              {openingErp ? "Opening…" : "Student Login / ERP"}
            </Text>
          </Pressable>
        </View>

        {erpFailed ? (
          <Text
            accessibilityRole="alert"
            accessibilityLiveRegion="assertive"
            style={styles.errorText}
          >
            The official ERP portal could not be opened. Try again when a
            connection is available.
          </Text>
        ) : null}

        <View style={styles.scrollCue} aria-hidden={true}>
          <Text style={styles.scrollCueText}>SCROLL TO EXPLORE</Text>
          <View style={styles.scrollCueLine} />
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  hero: {
    minHeight: 405,
    backgroundColor: theme.home.canvas,
    overflow: "hidden",
    justifyContent: "flex-end",
    position: "relative",
  },
  mediaStage: {
    position: "absolute",
    left: 0,
    right: 0,
    top: 0,
    bottom: 0,
    backgroundColor: theme.home.canvasElevated,
    overflow: "hidden",
  },
  orbitGlow: {
    position: "absolute",
    width: 420,
    height: 420,
    borderRadius: 210,
    backgroundColor: theme.home.cyanSoft,
    right: -145,
    top: -80,
    borderWidth: 1,
    borderColor: "rgba(91, 124, 255, 0.34)",
  },
  gridLineA: {
    position: "absolute",
    height: 1,
    width: "135%",
    backgroundColor: "rgba(56, 215, 255, 0.22)",
    transform: [{ rotate: "-18deg" }],
    left: -80,
    top: 170,
  },
  gridLineB: {
    position: "absolute",
    height: 1,
    width: "130%",
    backgroundColor: "rgba(138, 165, 255, 0.18)",
    transform: [{ rotate: "22deg" }],
    left: -60,
    top: 260,
  },
  horizon: {
    position: "absolute",
    left: 24,
    right: 24,
    top: 118,
    height: 138,
    borderTopLeftRadius: 120,
    borderTopRightRadius: 120,
    borderWidth: 1,
    borderBottomWidth: 0,
    borderColor: "rgba(255,255,255,0.10)",
  },
  mediaGate: {
    position: "absolute",
    top: 26,
    right: 20,
    borderRadius: theme.radii.pill,
    borderWidth: 1,
    borderColor: theme.home.hairline,
    backgroundColor: "rgba(5, 8, 20, 0.66)",
    paddingHorizontal: 10,
    paddingVertical: 6,
  },
  mediaGateText: {
    ...theme.typography.eyebrow,
    color: theme.home.textMuted,
    fontSize: 9,
    lineHeight: 12,
    letterSpacing: 1,
  },
  content: {
    paddingHorizontal: theme.spacing.lg,
    paddingBottom: theme.spacing.lg,
    gap: theme.spacing.lg,
  },
  prototypeChip: {
    alignSelf: "flex-start",
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderRadius: theme.radii.pill,
    borderWidth: 1,
    borderColor: theme.home.hairline,
    backgroundColor: "rgba(5, 8, 20, 0.72)",
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  prototypeDot: {
    width: 7,
    height: 7,
    borderRadius: 4,
    backgroundColor: theme.home.success,
  },
  prototypeText: {
    ...theme.typography.eyebrow,
    color: theme.home.textMuted,
    fontSize: 9,
    lineHeight: 12,
    letterSpacing: 0.8,
  },
  titleBlock: {
    gap: theme.spacing.sm,
    maxWidth: 560,
  },
  kicker: {
    ...theme.typography.eyebrow,
    color: theme.home.cyan,
  },
  title: {
    ...theme.typography.display,
    color: theme.home.text,
  },
  subtitle: {
    ...theme.typography.body,
    color: theme.home.textMuted,
    fontSize: 16,
    lineHeight: 24,
    maxWidth: 520,
  },
  actionRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 10,
  },
  primaryAction: {
    minHeight: 50,
    paddingHorizontal: 18,
    borderRadius: theme.radii.pill,
    backgroundColor: theme.home.text,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
  },
  primaryActionText: {
    ...theme.typography.cardTitle,
    color: theme.home.canvas,
  },
  actionArrow: {
    fontSize: 18,
    color: theme.home.electric,
    fontWeight: "800",
  },
  secondaryAction: {
    minHeight: 50,
    paddingHorizontal: 18,
    borderRadius: theme.radii.pill,
    borderWidth: 1,
    borderColor: theme.home.hairline,
    backgroundColor: "rgba(16, 29, 54, 0.72)",
    alignItems: "center",
    justifyContent: "center",
  },
  secondaryActionText: {
    ...theme.typography.cardTitle,
    color: theme.home.text,
    fontSize: 15,
  },
  actionPressed: {
    opacity: 0.78,
    transform: [{ scale: 0.985 }],
  },
  actionDisabled: {
    opacity: 0.58,
  },
  errorText: {
    ...theme.typography.caption,
    color: "#ffb4b4",
  },
  scrollCue: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
  },
  scrollCueText: {
    ...theme.typography.eyebrow,
    color: theme.home.textMuted,
    fontSize: 9,
    letterSpacing: 1.4,
  },
  scrollCueLine: {
    height: 1,
    width: 72,
    backgroundColor: theme.home.hairline,
  },
});

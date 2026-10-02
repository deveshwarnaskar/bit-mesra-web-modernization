import { useEffect, useRef } from "react";
import { AccessibilityInfo, Animated, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

const NODES = ["GPU", "AI", "DATA", "HPC"] as const;

export function TechVisionSection() {
  const pulse = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    let mounted = true;
    let loop: Animated.CompositeAnimation | undefined;

    void AccessibilityInfo.isReduceMotionEnabled().then((reducedMotion) => {
      if (!mounted || reducedMotion) return;
      loop = Animated.loop(
        Animated.sequence([
          Animated.timing(pulse, {
            toValue: 1,
            duration: 1800,
            useNativeDriver: true,
          }),
          Animated.timing(pulse, {
            toValue: 0,
            duration: 1800,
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

  const coreScale = pulse.interpolate({
    inputRange: [0, 1],
    outputRange: [0.92, 1.08],
  });
  const coreOpacity = pulse.interpolate({
    inputRange: [0, 1],
    outputRange: [0.62, 1],
  });

  return (
    <View style={styles.section}>
      <View style={styles.copy}>
        <Text style={styles.eyebrow}>COMPUTE · AI · RESEARCH</Text>
        <Text accessibilityRole="header" style={styles.title}>
          Technology should feel alive.
        </Text>
        <Text style={styles.body}>
          This layer is intentionally synthetic. It is a visual concept for
          future verified compute and infrastructure storytelling, not
          documentary server-room footage.
        </Text>
      </View>

      <View
        style={styles.visual}
        accessible
        accessibilityLabel="Illustrative compute network animation"
      >
        <View style={styles.ringOuter} aria-hidden={true} />
        <View style={styles.ringInner} aria-hidden={true} />
        <Animated.View
          style={[
            styles.core,
            {
              opacity: coreOpacity,
              transform: [{ scale: coreScale }],
            },
          ]}
          aria-hidden={true}
        >
          <View style={styles.coreDot} />
        </Animated.View>

        {NODES.map((node, index) => (
          <View
            key={node}
            style={[
              styles.node,
              index === 0
                ? styles.node0
                : index === 1
                  ? styles.node1
                  : index === 2
                    ? styles.node2
                    : styles.node3,
            ]}
          >
            <Text style={styles.nodeText}>{node}</Text>
          </View>
        ))}

        <View style={styles.scanLine} aria-hidden={true} />
        <Text style={styles.visualLabel}>
          SYNTHETIC VISUAL CONCEPT · MEDIA GATE ACTIVE
        </Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  section: {
    minHeight: 510,
    borderRadius: theme.radii.xxl,
    overflow: "hidden",
    backgroundColor: theme.home.panelElevated,
    borderWidth: 1,
    borderColor: theme.home.hairline,
    padding: theme.spacing.lg,
    gap: theme.spacing.xl,
  },
  copy: {
    gap: theme.spacing.sm,
    maxWidth: 560,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.home.cyan,
  },
  title: {
    ...theme.typography.title,
    color: theme.home.text,
    fontSize: 30,
    lineHeight: 35,
  },
  body: {
    ...theme.typography.body,
    color: theme.home.textMuted,
  },
  visual: {
    flex: 1,
    minHeight: 280,
    borderRadius: theme.radii.xl,
    backgroundColor: theme.home.canvas,
    borderWidth: 1,
    borderColor: theme.home.hairline,
    overflow: "hidden",
    alignItems: "center",
    justifyContent: "center",
  },
  ringOuter: {
    position: "absolute",
    width: 246,
    height: 246,
    borderRadius: 123,
    borderWidth: 1,
    borderColor: "rgba(56,215,255,0.22)",
  },
  ringInner: {
    position: "absolute",
    width: 148,
    height: 148,
    borderRadius: 74,
    borderWidth: 1,
    borderColor: "rgba(138,165,255,0.36)",
  },
  core: {
    width: 82,
    height: 82,
    borderRadius: 41,
    borderWidth: 1,
    borderColor: theme.home.cyan,
    backgroundColor: "rgba(56,215,255,0.12)",
    alignItems: "center",
    justifyContent: "center",
  },
  coreDot: {
    width: 18,
    height: 18,
    borderRadius: 9,
    backgroundColor: theme.home.cyan,
  },
  node: {
    position: "absolute",
    minWidth: 54,
    height: 32,
    paddingHorizontal: 10,
    borderRadius: theme.radii.pill,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: theme.home.glass,
    borderWidth: 1,
    borderColor: theme.home.hairline,
  },
  node0: {
    top: 26,
    left: 22,
  },
  node1: {
    top: 58,
    right: 20,
  },
  node2: {
    bottom: 54,
    left: 30,
  },
  node3: {
    bottom: 26,
    right: 28,
  },
  nodeText: {
    ...theme.typography.eyebrow,
    color: theme.home.text,
    fontSize: 9,
  },
  scanLine: {
    position: "absolute",
    height: 1,
    left: 18,
    right: 18,
    top: "50%",
    backgroundColor: "rgba(56,215,255,0.18)",
  },
  visualLabel: {
    position: "absolute",
    left: 14,
    right: 14,
    bottom: 10,
    textAlign: "center",
    ...theme.typography.eyebrow,
    color: theme.home.textMuted,
    fontSize: 8,
    letterSpacing: 0.9,
  },
});

import { LinearGradient } from "expo-linear-gradient";
import { useEffect, useRef } from "react";
import { Animated, Easing, StyleSheet, View } from "react-native";

type ArtVariant = "home" | "academics" | "events" | "research";

const PALETTES: Record<ArtVariant, readonly [string, string, string, string]> = {
  home: ["#7C3AED", "#FF3D8D", "#2DE2E6", "#FF7A45"],
  academics: ["#5B21B6", "#2DE2E6", "#A3FF12", "#FF4FD8"],
  events: ["#FF3D8D", "#FF7A45", "#7C3AED", "#FFD166"],
  research: ["#2DE2E6", "#7C3AED", "#FF3D8D", "#5EEAD4"],
};

export function ArtBackdrop({ variant }: { variant: ArtVariant }) {
  const drift = useRef(new Animated.Value(0)).current;
  const pulse = useRef(new Animated.Value(0)).current;
  const colors = PALETTES[variant];

  useEffect(() => {
    const animation = Animated.parallel([
      Animated.loop(
        Animated.sequence([
          Animated.timing(drift, { toValue: 1, duration: 7200, easing: Easing.inOut(Easing.sin), useNativeDriver: true }),
          Animated.timing(drift, { toValue: 0, duration: 7200, easing: Easing.inOut(Easing.sin), useNativeDriver: true }),
        ])
      ),
      Animated.loop(
        Animated.sequence([
          Animated.timing(pulse, { toValue: 1, duration: 5200, easing: Easing.inOut(Easing.quad), useNativeDriver: true }),
          Animated.timing(pulse, { toValue: 0, duration: 5200, easing: Easing.inOut(Easing.quad), useNativeDriver: true }),
        ])
      ),
    ]);
    animation.start();
    return () => animation.stop();
  }, [drift, pulse]);

  const driftX = drift.interpolate({ inputRange: [0, 1], outputRange: [-24, 42] });
  const driftY = drift.interpolate({ inputRange: [0, 1], outputRange: [8, -32] });
  const reverseX = drift.interpolate({ inputRange: [0, 1], outputRange: [36, -26] });
  const scale = pulse.interpolate({ inputRange: [0, 1], outputRange: [0.88, 1.14] });
  const opacity = pulse.interpolate({ inputRange: [0, 1], outputRange: [0.28, 0.48] });

  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill}>
      <LinearGradient
        colors={["rgba(9,7,28,0.18)", "rgba(9,7,28,0.68)", "#09071C"]}
        locations={[0, 0.5, 1]}
        style={StyleSheet.absoluteFill}
      />
      <Animated.View style={[styles.orb, styles.orbOne, { backgroundColor: colors[0], opacity, transform: [{ translateX: driftX }, { translateY: driftY }, { scale }] }]} />
      <Animated.View style={[styles.orb, styles.orbTwo, { backgroundColor: colors[1], opacity: 0.28, transform: [{ translateX: reverseX }, { translateY: driftY }, { scale }] }]} />
      <Animated.View style={[styles.orb, styles.orbThree, { backgroundColor: colors[2], opacity: 0.24, transform: [{ translateX: driftX }, { scale }] }]} />
      <View style={[styles.ribbon, { backgroundColor: colors[3] }]} />
      <View style={styles.meshA} />
      <View style={styles.meshB} />
    </View>
  );
}

const styles = StyleSheet.create({
  orb: { position: "absolute", borderRadius: 999 },
  orbOne: { width: 250, height: 250, top: -54, left: -92 },
  orbTwo: { width: 220, height: 220, top: 154, right: -112 },
  orbThree: { width: 180, height: 180, bottom: 92, left: -72 },
  ribbon: { position: "absolute", width: 310, height: 22, right: -104, top: 118, opacity: 0.22, transform: [{ rotate: "-31deg" }] },
  meshA: { position: "absolute", width: 190, height: 190, right: -38, top: 42, borderWidth: 1, borderColor: "rgba(255,255,255,0.13)", borderRadius: 38, transform: [{ rotate: "18deg" }] },
  meshB: { position: "absolute", width: 136, height: 136, left: 22, bottom: 120, borderWidth: 1, borderColor: "rgba(45,226,230,0.16)", borderRadius: 68 },
});

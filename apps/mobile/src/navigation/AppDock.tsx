import { LinearGradient } from "expo-linear-gradient";
import { router, usePathname } from "expo-router";
import { Alert, Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { openOfficialErp } from "../config/externalLinks";

const TABS = [
  { label: "Home", path: "/", icon: "⌂", kind: "route" },
  { label: "Branches", path: "/academics", icon: "▦", kind: "route" },
  { label: "ERP", path: null, icon: "ERP", kind: "erp" },
  { label: "Events", path: "/news-events", icon: "✦", kind: "route" },
  { label: "Facilities", path: "/research", icon: "◈", kind: "route" },
] as const;
export function AppDock() {
  const pathname = usePathname();
  return <SafeAreaView edges={["bottom"]} style={styles.safeDock}>
    <View style={styles.dock}>
      <LinearGradient pointerEvents="none" colors={["#FFFFFF", "#FFF8E9", "#F9F0E2"]}
        start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={styles.dockWash} />
      <LinearGradient pointerEvents="none" colors={["#FFF7D8", "#D9AD55", "#FFF7D8"]}
        start={{ x: 0, y: 0 }} end={{ x: 1, y: 0 }} style={styles.goldEdge} />
      {TABS.map((item) => {
        const isErp = item.kind === "erp";
        const active = item.path
          ? pathname === item.path || (item.path === "/academics" && pathname === "/directory")
          : false;
        return <Pressable key={item.label}
          accessibilityRole={isErp ? "link" : "tab"}
          accessibilityState={isErp ? undefined : { selected: active }}
          accessibilityLabel={isErp ? "Student Login / ERP: open official BIT Mesra ERP" : item.label}
          onPress={() => {
            if (isErp) {
              void openOfficialErp().then((opened) => {
                if (!opened) Alert.alert("ERP could not open", "The official portal could not be opened on this device.");
              });
            } else if (item.path) router.push(item.path as never);
          }}
          style={({ pressed }) => [styles.tab, isErp && styles.erpTab, active && styles.tabActive, pressed && styles.pressed]}>
          {active ? <View style={styles.activeMark} /> : null}
          <View style={[styles.iconShell, isErp && styles.erpIconShell]}>
            {isErp ? <LinearGradient pointerEvents="none" colors={["#F0465B", "#B61743"]}
              start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={styles.erpFill} /> : null}
            <Text style={[styles.icon, active && styles.iconActive, isErp && styles.erpIcon]}>{item.icon}</Text>
          </View>
          <Text style={[styles.label, active && styles.labelActive, isErp && styles.erpLabel]}>{item.label}</Text>
        </Pressable>;
      })}
    </View>
  </SafeAreaView>;
}
const styles = StyleSheet.create({
  safeDock: { backgroundColor: "#F4ECE7", paddingHorizontal: 15, paddingTop: 0 },
  dock: {
    height: 72, marginTop: -11, marginBottom: 3, flexDirection: "row",
    alignItems: "center", justifyContent: "space-around", paddingHorizontal: 3,
    borderWidth: 1, borderColor: "rgba(180,130,50,0.57)", borderRadius: 23,
    backgroundColor: "#FFF9ED", shadowColor: "#61233D",
    shadowOpacity: 0.18, shadowRadius: 17, shadowOffset: { width: 0, height: 7 }, elevation: 13,
  },
  dockWash: { ...StyleSheet.absoluteFill, borderRadius: 23 },
  goldEdge: { position: "absolute", top: 1, left: 22, right: 22, height: 2, borderRadius: 2 },
  tab: { width: "20%", minHeight: 58, borderRadius: 17, alignItems: "center", justifyContent: "center", gap: 2 },
  erpTab: { transform: [{ translateY: -8 }] },
  tabActive: { backgroundColor: "rgba(192,34,71,0.08)" },
  activeMark: { position: "absolute", top: 3, width: 14, height: 3, borderRadius: 3, backgroundColor: "#D4A846" },
  pressed: { opacity: 0.72, transform: [{ scale: 0.96 }] },
  iconShell: { width: 34, height: 29, alignItems: "center", justifyContent: "center" },
  erpIconShell: {
    width: 44, height: 44, borderRadius: 22, borderWidth: 2, borderColor: "#FFFFFF",
    backgroundColor: "#B61743", alignItems: "center", justifyContent: "center",
    shadowColor: "#B61743", shadowOpacity: 0.24, shadowRadius: 11,
    shadowOffset: { width: 0, height: 5 }, elevation: 7,
  },
  erpFill: { ...StyleSheet.absoluteFill, borderRadius: 22 },
  icon: { color: "#765969", fontSize: 21, lineHeight: 24, fontWeight: "700" },
  iconActive: { color: "#B61743" },
  erpIcon: { color: "#FFFFFF", fontSize: 10, lineHeight: 14, fontWeight: "900", letterSpacing: 0.4 },
  label: { color: "#655361", fontSize: 9, lineHeight: 12, fontWeight: "700" },
  labelActive: { color: "#A81E47", fontWeight: "900" },
  erpLabel: { color: "#B61743", fontSize: 9, fontWeight: "900" },
});

import { router, usePathname } from "expo-router";
import { Alert, Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { openOfficialErp } from "../config/externalLinks";

const TABS = [
  { label: "Home", path: "/", icon: "⌂", kind: "route" },
  { label: "Branches", path: "/academics", icon: "▦", kind: "route" },
  { label: "ERP", path: null, icon: "↗", kind: "erp" },
  { label: "Events", path: "/news-events", icon: "✦", kind: "route" },
  { label: "Facilities", path: "/research", icon: "◈", kind: "route" },
] as const;

export function AppDock() {
  const pathname = usePathname();

  return (
    <SafeAreaView edges={["bottom"]} style={styles.safeDock}>
      <View style={styles.dock}>
        {TABS.map((item) => {
          const isErp = item.kind === "erp";
          const active = item.path
            ? pathname === item.path || (item.path === "/academics" && pathname === "/directory")
            : false;

          return (
            <Pressable
              key={item.label}
              accessibilityRole={isErp ? "link" : "tab"}
              accessibilityState={isErp ? undefined : { selected: active }}
              accessibilityLabel={
                isErp
                  ? "Student Login / ERP: open official BIT Mesra ERP"
                  : item.label
              }
              onPress={() => {
                if (isErp) {
                  void openOfficialErp().then((opened) => {
                    if (!opened) Alert.alert("ERP could not open", "The official portal could not be opened on this device.");
                  });
                } else if (item.path) {
                  router.push(item.path as never);
                }
              }}
              style={({ pressed }) => [
                styles.tab,
                isErp && styles.erpTab,
                active && styles.tabActive,
                pressed && styles.pressed,
              ]}
            >
              {isErp ? <View style={styles.erpHalo} /> : null}
              <View style={[styles.iconShell, isErp && styles.erpIconShell]}>
                <Text
                  style={[
                    styles.icon,
                    active && styles.iconActive,
                    isErp && styles.erpIcon,
                  ]}
                >
                  {item.icon}
                </Text>
              </View>
              <Text
                style={[
                  styles.label,
                  active && styles.labelActive,
                  isErp && styles.erpLabel,
                ]}
              >
                {item.label}
              </Text>
            </Pressable>
          );
        })}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeDock: { backgroundColor: "#F4ECE7", paddingHorizontal: 12, paddingTop: 4 },
  dock: {
    height: 69,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-around",
    paddingHorizontal: 4,
    borderWidth: 1,
    borderColor: "rgba(181,34,71,0.22)",
    borderRadius: 22,
    backgroundColor: "rgba(255,248,243,0.93)",
  },
  tab: {
    width: "20%",
    minHeight: 58,
    borderRadius: 18,
    alignItems: "center",
    justifyContent: "center",
    gap: 2,
  },
  erpTab: { transform: [{ translateY: -4 }] },
  tabActive: { backgroundColor: "rgba(181,34,71,0.15)" },
  pressed: { opacity: 0.7, transform: [{ scale: 0.96 }] },
  erpHalo: {
    position: "absolute",
    top: 4,
    width: 52,
    height: 52,
    borderRadius: 26,
    backgroundColor: "rgba(210,154,75,0.24)",
  },
  iconShell: {
    width: 30,
    height: 28,
    alignItems: "center",
    justifyContent: "center",
  },
  erpIconShell: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: "#C22A50",
    shadowColor: "#C22A50",
    shadowOpacity: 0.18,
    shadowRadius: 10,
    shadowOffset: { width: 0, height: 4 },
    elevation: 7,
  },
  icon: {
    color: "#71565E",
    fontSize: 20,
    lineHeight: 22,
    fontWeight: "700",
  },
  iconActive: { color: "#B52247" },
  erpIcon: { color: "#FFFFFF", fontSize: 20, fontWeight: "900" },
  label: {
    color: "#71565E",
    fontSize: 9,
    lineHeight: 12,
    fontWeight: "700",
  },
  labelActive: { color: "#B52247", fontWeight: "900" },
  erpLabel: {
    color: "#B52247",
    fontSize: 10,
    fontWeight: "900",
  },
});

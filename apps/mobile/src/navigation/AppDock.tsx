import { router, usePathname } from "expo-router";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { openOfficialErp } from "../config/externalLinks";

const TABS = [
  { label: "Home", path: "/", icon: "⌂", kind: "route" },
  { label: "Departments", path: "/academics", icon: "▦", kind: "route" },
  { label: "ERP", path: null, icon: "↗", kind: "erp" },
  { label: "Faculty", path: "/directory", icon: "◎", kind: "route" },
  { label: "Updates", path: "/news-events", icon: "◉", kind: "route" },
] as const;

export function AppDock() {
  const pathname = usePathname();

  return (
    <SafeAreaView edges={["bottom"]} style={styles.safeDock}>
      <View style={styles.dock}>
        {TABS.map((item) => {
          const isErp = item.kind === "erp";
          const active = item.path ? pathname === item.path : false;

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
                  void openOfficialErp();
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
  safeDock: { backgroundColor: "#FFFDF9" },
  dock: {
    height: 72,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-around",
    paddingHorizontal: 5,
    borderTopWidth: 1,
    borderTopColor: "#DED3C5",
    backgroundColor: "#FFFDF9",
  },
  tab: {
    width: "20%",
    minHeight: 58,
    borderRadius: 18,
    alignItems: "center",
    justifyContent: "center",
    gap: 2,
  },
  erpTab: { transform: [{ translateY: -8 }] },
  tabActive: { backgroundColor: "#F3E8E2" },
  pressed: { opacity: 0.7, transform: [{ scale: 0.96 }] },
  erpHalo: {
    position: "absolute",
    top: -8,
    width: 62,
    height: 62,
    borderRadius: 31,
    backgroundColor: "rgba(122, 38, 53, 0.10)",
  },
  iconShell: {
    width: 30,
    height: 28,
    alignItems: "center",
    justifyContent: "center",
  },
  erpIconShell: {
    width: 52,
    height: 52,
    borderRadius: 26,
    backgroundColor: "#7A2635",
    shadowColor: "#5E1826",
    shadowOpacity: 0.18,
    shadowRadius: 10,
    shadowOffset: { width: 0, height: 4 },
    elevation: 7,
  },
  icon: {
    color: "#6F7478",
    fontSize: 20,
    lineHeight: 22,
    fontWeight: "700",
  },
  iconActive: { color: "#7A2635" },
  erpIcon: { color: "#FFFFFF", fontSize: 20, fontWeight: "900" },
  label: {
    color: "#6F7478",
    fontSize: 9,
    lineHeight: 12,
    fontWeight: "700",
  },
  labelActive: { color: "#7A2635", fontWeight: "900" },
  erpLabel: {
    color: "#7A2635",
    fontSize: 10,
    fontWeight: "900",
  },
});

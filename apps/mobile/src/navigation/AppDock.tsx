import { router, usePathname } from "expo-router";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { openOfficialErp } from "../config/externalLinks";
import { theme } from "../theme";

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
        {TABS.map((item, index) => {
          const isErp = item.kind === "erp";
          const active = item.path ? pathname === item.path : false;

          return (
            <Pressable
              key={item.label}
              accessibilityRole={isErp ? "link" : "tab"}
              accessibilityState={isErp ? undefined : { selected: active }}
              accessibilityLabel={
                isErp ? "Student Login / ERP: open official BIT Mesra ERP" : item.label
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
  safeDock: {
    backgroundColor: "#050A12",
  },
  dock: {
    height: 72,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-around",
    paddingHorizontal: 5,
    borderTopWidth: 1,
    borderTopColor: "rgba(141, 162, 184, 0.18)",
    backgroundColor: "rgba(7, 16, 27, 0.98)",
  },
  tab: {
    width: "20%",
    minHeight: 58,
    borderRadius: 18,
    alignItems: "center",
    justifyContent: "center",
    gap: 2,
  },
  erpTab: {
    transform: [{ translateY: -8 }],
  },
  tabActive: {
    backgroundColor: "rgba(80, 221, 251, 0.08)",
  },
  pressed: {
    opacity: 0.68,
    transform: [{ scale: 0.96 }],
  },
  erpHalo: {
    position: "absolute",
    top: -8,
    width: 62,
    height: 62,
    borderRadius: 31,
    backgroundColor: "rgba(80, 221, 251, 0.12)",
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
    backgroundColor: "#50DDFB",
    shadowColor: "#50DDFB",
    shadowOpacity: 0.28,
    shadowRadius: 14,
    shadowOffset: { width: 0, height: 3 },
    elevation: 8,
  },
  icon: {
    color: "#8DA2B8",
    fontSize: 20,
    lineHeight: 22,
    fontWeight: "600",
  },
  iconActive: {
    color: "#56E0FB",
  },
  erpIcon: {
    color: "#04131B",
    fontSize: 20,
    fontWeight: "900",
  },
  label: {
    color: "#8DA2B8",
    fontSize: 9,
    lineHeight: 12,
    fontWeight: "600",
  },
  labelActive: {
    color: "#F3F7FC",
  },
  erpLabel: {
    color: "#F3F7FC",
    fontSize: 10,
    fontWeight: "800",
  },
});

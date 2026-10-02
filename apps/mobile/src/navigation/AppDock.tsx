import { router, usePathname } from "expo-router";
import { useMemo, useState } from "react";
import {
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { openOfficialErp } from "../config/externalLinks";
import { PUBLIC_ROUTES } from "./publicRoutes";
import { theme } from "../theme";

const PRIMARY_TABS = [
  { label: "Home", path: "/", icon: "⌂" },
  { label: "Explore", path: "/academics", icon: "◇" },
  { label: "Search", path: "/search", icon: "⌕" },
  { label: "Updates", path: "/news-events", icon: "◉" },
] as const;

const PRIMARY_PATHS = new Set(PRIMARY_TABS.map((item) => item.path));

export function AppDock() {
  const pathname = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);
  const moreRoutes = useMemo(
    () => PUBLIC_ROUTES.filter((route) => !PRIMARY_PATHS.has(route.path as never)),
    [],
  );

  return (
    <>
      <SafeAreaView edges={["bottom"]} style={styles.safeDock}>
        <View style={styles.dock}>
          {PRIMARY_TABS.map((item) => {
            const active = pathname === item.path;
            return (
              <Pressable
                key={item.path}
                accessibilityRole="tab"
                accessibilityState={{ selected: active }}
                accessibilityLabel={item.label}
                onPress={() => router.push(item.path as never)}
                style={({ pressed }) => [
                  styles.tab,
                  active && styles.tabActive,
                  pressed && styles.pressed,
                ]}
              >
                <Text style={[styles.icon, active && styles.iconActive]}>
                  {item.icon}
                </Text>
                <Text style={[styles.label, active && styles.labelActive]}>
                  {item.label}
                </Text>
              </Pressable>
            );
          })}
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="More sections"
            onPress={() => setMenuOpen(true)}
            style={({ pressed }) => [styles.tab, pressed && styles.pressed]}
          >
            <Text style={styles.icon}>≡</Text>
            <Text style={styles.label}>More</Text>
          </Pressable>
        </View>
      </SafeAreaView>

      <Modal
        animationType="slide"
        transparent
        visible={menuOpen}
        onRequestClose={() => setMenuOpen(false)}
      >
        <View style={styles.modalBackdrop}>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Close more menu"
            onPress={() => setMenuOpen(false)}
            style={StyleSheet.absoluteFill}
          />
          <SafeAreaView edges={["bottom"]} style={styles.sheet}>
            <View style={styles.handle} />
            <View style={styles.sheetHeader}>
              <View>
                <Text style={styles.sheetEyebrow}>BIT MESRA</Text>
                <Text accessibilityRole="header" style={styles.sheetTitle}>
                  More
                </Text>
              </View>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Close"
                onPress={() => setMenuOpen(false)}
                style={styles.closeButton}
              >
                <Text style={styles.closeText}>×</Text>
              </Pressable>
            </View>

            <ScrollView
              style={styles.menuScroll}
              contentContainerStyle={styles.menuGrid}
              showsVerticalScrollIndicator={false}
            >
              {moreRoutes.map((route) => (
                <Pressable
                  key={route.path}
                  accessibilityRole="link"
                  accessibilityLabel={route.label}
                  onPress={() => {
                    setMenuOpen(false);
                    router.push(route.path as never);
                  }}
                  style={({ pressed }) => [
                    styles.menuItem,
                    pressed && styles.pressed,
                  ]}
                >
                  <Text style={styles.menuEyebrow}>
                    {(route.eyebrow || "PUBLIC").toUpperCase()}
                  </Text>
                  <Text style={styles.menuTitle}>{route.label}</Text>
                  <Text style={styles.menuDescription} numberOfLines={2}>
                    {route.description}
                  </Text>
                </Pressable>
              ))}

              <Pressable
                accessibilityRole="link"
                accessibilityLabel="Student Login / ERP"
                onPress={() => {
                  setMenuOpen(false);
                  void openOfficialErp();
                }}
                style={({ pressed }) => [
                  styles.erpItem,
                  pressed && styles.pressed,
                ]}
              >
                <Text style={styles.menuEyebrow}>STUDENT SERVICES</Text>
                <Text style={styles.erpTitle}>Student Login / ERP ↗</Text>
                <Text style={styles.menuDescription}>
                  Opens the official BIT Mesra ERP externally.
                </Text>
              </Pressable>
            </ScrollView>
          </SafeAreaView>
        </View>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  safeDock: {
    backgroundColor: theme.home.canvas,
  },
  dock: {
    height: 68,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-around",
    paddingHorizontal: 8,
    borderTopWidth: 1,
    borderTopColor: theme.home.hairline,
    backgroundColor: "#070c18",
  },
  tab: {
    minWidth: 60,
    minHeight: 52,
    borderRadius: 18,
    alignItems: "center",
    justifyContent: "center",
    gap: 2,
    paddingHorizontal: 6,
  },
  tabActive: {
    backgroundColor: "rgba(56, 215, 255, 0.10)",
  },
  pressed: {
    opacity: 0.68,
    transform: [{ scale: 0.97 }],
  },
  icon: {
    color: theme.home.textMuted,
    fontSize: 22,
    lineHeight: 24,
    fontWeight: "500",
  },
  iconActive: {
    color: theme.home.cyan,
  },
  label: {
    color: theme.home.textMuted,
    fontSize: 10,
    lineHeight: 13,
    fontWeight: "600",
  },
  labelActive: {
    color: theme.home.text,
  },
  modalBackdrop: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: "rgba(0,0,0,0.55)",
  },
  sheet: {
    maxHeight: "72%",
    backgroundColor: "#0a1020",
    borderTopLeftRadius: 28,
    borderTopRightRadius: 28,
    borderWidth: 1,
    borderColor: theme.home.hairline,
    overflow: "hidden",
  },
  handle: {
    width: 42,
    height: 4,
    borderRadius: 2,
    backgroundColor: "rgba(255,255,255,0.24)",
    alignSelf: "center",
    marginTop: 10,
  },
  sheetHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 20,
    paddingTop: 16,
    paddingBottom: 12,
  },
  sheetEyebrow: {
    ...theme.typography.eyebrow,
    color: theme.home.cyan,
    fontSize: 9,
  },
  sheetTitle: {
    ...theme.typography.title,
    color: theme.home.text,
    fontSize: 28,
  },
  closeButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: theme.home.panel,
  },
  closeText: {
    color: theme.home.text,
    fontSize: 28,
    lineHeight: 30,
  },
  menuScroll: {
    flexGrow: 0,
  },
  menuGrid: {
    paddingHorizontal: 16,
    paddingBottom: 20,
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 10,
  },
  menuItem: {
    flexBasis: "47%",
    flexGrow: 1,
    minHeight: 118,
    borderRadius: 20,
    backgroundColor: theme.home.panel,
    borderWidth: 1,
    borderColor: theme.home.hairline,
    padding: 14,
    gap: 5,
  },
  menuEyebrow: {
    ...theme.typography.eyebrow,
    color: theme.home.textMuted,
    fontSize: 8,
  },
  menuTitle: {
    ...theme.typography.cardTitle,
    color: theme.home.text,
  },
  menuDescription: {
    ...theme.typography.caption,
    color: theme.home.textMuted,
    fontSize: 11,
    lineHeight: 15,
  },
  erpItem: {
    width: "100%",
    minHeight: 96,
    borderRadius: 20,
    backgroundColor: "rgba(56, 215, 255, 0.10)",
    borderWidth: 1,
    borderColor: "rgba(56, 215, 255, 0.28)",
    padding: 14,
    gap: 5,
  },
  erpTitle: {
    ...theme.typography.cardTitle,
    color: theme.home.cyan,
  },
});

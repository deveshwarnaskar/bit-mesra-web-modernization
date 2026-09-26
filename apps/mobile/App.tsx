import { StatusBar } from "expo-status-bar";
import { StyleSheet, Text, View } from "react-native";

const PROTOTYPE_LABEL = "UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE";

export default function App() {
  return (
    <View style={styles.screen}>
      <View style={styles.card} accessible accessibilityLabel="BIT Mesra modernization prototype">
        <Text style={styles.eyebrow}>{PROTOTYPE_LABEL}</Text>
        <Text accessibilityRole="header" style={styles.title}>
          BIT Mesra modernization
        </Text>
        <Text style={styles.body}>
          Mobile application foundation. Public institutional content will be
          supplied through reviewed shared contracts; no private student or
          staff systems are included.
        </Text>
        <View style={styles.status} accessible accessibilityLabel="Foundation status: ready">
          <Text style={styles.statusText}>Foundation ready</Text>
        </View>
      </View>
      <StatusBar style="auto" />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    justifyContent: "center",
    backgroundColor: "#f8fafc",
    paddingHorizontal: 24,
    paddingVertical: 48,
  },
  card: {
    width: "100%",
    maxWidth: 640,
    alignSelf: "center",
    borderWidth: 1,
    borderColor: "#cbd5e1",
    borderRadius: 16,
    backgroundColor: "#ffffff",
    padding: 24,
    gap: 14,
  },
  eyebrow: {
    color: "#1d4ed8",
    fontSize: 12,
    fontWeight: "700",
    letterSpacing: 1.1,
  },
  title: {
    color: "#0f172a",
    fontSize: 32,
    lineHeight: 38,
    fontWeight: "700",
  },
  body: {
    color: "#475569",
    fontSize: 17,
    lineHeight: 26,
  },
  status: {
    alignSelf: "flex-start",
    borderRadius: 999,
    backgroundColor: "#dcfce7",
    paddingHorizontal: 12,
    paddingVertical: 7,
  },
  statusText: {
    color: "#166534",
    fontSize: 14,
    fontWeight: "600",
  },
});

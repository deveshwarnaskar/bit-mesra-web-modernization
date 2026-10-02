import { Stack, usePathname } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { StyleSheet, View } from "react-native";
import { AppDock } from "../src/navigation/AppDock";
import { AppErrorBoundary } from "../src/quality/AppErrorBoundary";
import { theme } from "../src/theme";

export default function RootLayout() {
  const pathname = usePathname();
  return (
    <AppErrorBoundary>
      <View style={styles.root}>
        <Stack
          screenOptions={{
            headerStyle: {
              backgroundColor: theme.home.canvas,
            },
            headerTintColor: theme.home.text,
            headerTitleStyle: {
              fontWeight: "700",
              fontSize: 17,
            },
            headerShadowVisible: false,
            contentStyle: {
              backgroundColor: theme.home.canvas,
            },
          }}
        >
          <Stack.Screen
            name="index"
            options={{
              title: "BIT Mesra",
              headerShown: false,
            }}
          />
          <Stack.Screen name="about" options={{ title: "About" }} />
          <Stack.Screen name="admissions" options={{ title: "Admissions" }} />
          <Stack.Screen name="academics" options={{ title: "Departments", headerShown: false }} />
          <Stack.Screen name="research" options={{ title: "Research" }} />
          <Stack.Screen name="campus-life" options={{ title: "Campus Life" }} />
          <Stack.Screen name="placements" options={{ title: "Placements" }} />
          <Stack.Screen name="news-events" options={{ title: "Updates", headerShown: false }} />
          <Stack.Screen name="campuses" options={{ title: "Campuses" }} />
          <Stack.Screen name="notices" options={{ title: "Notices" }} />
          <Stack.Screen name="search" options={{ title: "Search" }} />
          <Stack.Screen name="directory" options={{ title: "Faculty", headerShown: false }} />
          <Stack.Screen name="+not-found" options={{ title: "Page Not Found" }} />
        </Stack>
        {pathname === "/" ? null : <AppDock />}
      </View>
      <StatusBar style="light" />
    </AppErrorBoundary>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: theme.home.canvas,
  },
});

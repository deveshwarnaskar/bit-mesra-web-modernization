import { Component, type ReactNode } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

interface AppErrorBoundaryProps {
  readonly children: ReactNode;
}

interface AppErrorBoundaryState {
  readonly hasError: boolean;
}

export class AppErrorBoundary extends Component<
  AppErrorBoundaryProps,
  AppErrorBoundaryState
> {
  state: AppErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): AppErrorBoundaryState {
    return { hasError: true };
  }

  private reset = () => {
    this.setState({ hasError: false });
  };

  render() {
    if (!this.state.hasError) {
      return this.props.children;
    }

    return (
      <View
        accessible
        accessibilityLiveRegion="assertive"
        style={styles.screen}
      >
        <View style={styles.card}>
          <Text style={styles.eyebrow}>APP RECOVERY</Text>
          <Text accessibilityRole="header" style={styles.title}>
            This screen could not be displayed
          </Text>
          <Text style={styles.body}>
            This app does not access or store ERP account data.
            Try loading the screen again. If the problem continues, restart
            the prototype.
          </Text>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Try loading the application again"
            onPress={this.reset}
            style={({ pressed }) => [
              styles.button,
              pressed && styles.buttonPressed,
            ]}
          >
            <Text style={styles.buttonText}>Try again</Text>
          </Pressable>
        </View>
      </View>
    );
  }
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    justifyContent: "center",
    backgroundColor: theme.colors.background,
    padding: theme.spacing.lg,
  },
  card: {
    width: "100%",
    maxWidth: 560,
    alignSelf: "center",
    gap: theme.spacing.md,
    padding: theme.spacing.lg,
    borderRadius: theme.radii.xl,
    borderWidth: 1,
    borderColor: theme.colors.border,
    backgroundColor: theme.colors.surface,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.colors.accent,
  },
  title: {
    ...theme.typography.title,
    color: theme.colors.heading,
  },
  body: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
  },
  button: {
    minHeight: 48,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: theme.spacing.lg,
    paddingVertical: theme.spacing.md,
    borderRadius: theme.radii.md,
    backgroundColor: theme.colors.accent,
  },
  buttonPressed: {
    backgroundColor: theme.colors.accentHover,
  },
  buttonText: {
    ...theme.typography.cardTitle,
    color: theme.colors.accentContrast,
  },
});


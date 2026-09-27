import type { ReactNode } from "react";
import { StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

interface HomeSectionProps {
  readonly title: string;
  readonly eyebrow?: string;
  readonly subtitle?: string;
  readonly children: ReactNode;
}

export function HomeSection({
  title,
  eyebrow,
  subtitle,
  children,
}: HomeSectionProps) {
  return (
    <View style={styles.container}>
      <View style={styles.header}>
        {eyebrow && <Text style={styles.eyebrow}>{eyebrow.toUpperCase()}</Text>}
        <Text accessibilityRole="header" style={styles.title}>
          {title}
        </Text>
        {subtitle && <Text style={styles.subtitle}>{subtitle}</Text>}
      </View>
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: theme.spacing.md,
  },
  header: {
    gap: theme.spacing.xs,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.colors.accent,
  },
  title: {
    ...theme.typography.subtitle,
    color: theme.colors.heading,
  },
  subtitle: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
  },
});

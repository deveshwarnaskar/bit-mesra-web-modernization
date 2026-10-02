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
        {eyebrow ? (
          <Text style={styles.eyebrow}>{eyebrow.toUpperCase()}</Text>
        ) : null}
        <Text accessibilityRole="header" style={styles.title}>
          {title}
        </Text>
        {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}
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
    gap: 6,
    maxWidth: 580,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.home.cyan,
    fontSize: 10,
  },
  title: {
    ...theme.typography.title,
    color: theme.home.text,
    fontSize: 28,
    lineHeight: 33,
  },
  subtitle: {
    ...theme.typography.body,
    color: theme.home.textMuted,
  },
});

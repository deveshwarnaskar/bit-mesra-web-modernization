import { StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";

interface UpdatesHeaderProps {
  readonly title: string;
  readonly eyebrow: string;
  readonly description: string;
}

export function UpdatesHeader({ title, eyebrow, description }: UpdatesHeaderProps) {
  return (
    <View style={styles.container}>
      <Text style={styles.eyebrow}>{eyebrow}</Text>
      <Text accessibilityRole="header" style={styles.title}>
        {title}
      </Text>
      <Text style={styles.description}>{description}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: theme.spacing.xs,
    marginBottom: theme.spacing.md,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: "#FF705F",
  },
  title: {
    ...theme.typography.title,
    color: "#FFF8F3",
  },
  description: {
    ...theme.typography.body,
    color: "#D8CDEC",
  },
});

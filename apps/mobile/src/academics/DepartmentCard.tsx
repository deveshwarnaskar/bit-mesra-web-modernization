import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import type { AcademicDepartmentCardModel } from "./academicsModel";

export interface DepartmentCardProps {
  readonly department: AcademicDepartmentCardModel;
  readonly onSelect: (department: AcademicDepartmentCardModel) => void;
}

export function DepartmentCard({ department, onSelect }: DepartmentCardProps) {
  const programCount = department.programIds.length;
  const decoration = getDepartmentDecoration(department.title);

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`Department: ${department.title}${department.code ? `, code ${department.code}` : ""}. View details.`}
      style={({ pressed }) => [styles.card, { backgroundColor: decoration.color + "1F", borderLeftColor: decoration.color }, pressed && styles.pressed]}
      onPress={() => onSelect(department)}
    >
      <View pointerEvents="none" style={[styles.decoration, { borderColor: decoration.color }]}>
        <Text style={[styles.decorationGlyph, { color: decoration.color }]}>{decoration.glyph}</Text>
      </View>
      <View style={styles.headerRow}>
        <Text style={styles.title}>{department.title}</Text>
        {department.code && (
          <View style={styles.codeBadge}>
            <Text style={styles.codeText}>{department.code}</Text>
          </View>
        )}
      </View>

      {department.location && (
        <Text style={styles.locationText}>Location: {department.location}</Text>
      )}

      {department.summary && (
        <Text style={styles.summaryText} numberOfLines={2}>
          {department.summary}
        </Text>
      )}

      {department.sourceCopyText ? (
        <Text style={styles.previewText} numberOfLines={3}>
          {department.sourceCopyText}
        </Text>
      ) : null}

      <View style={styles.footerRow}>
        {programCount > 0 && (
          <Text style={styles.metaText}>{programCount} programmes</Text>
        )}
        <Text style={styles.actionText}>View details →</Text>
      </View>
    </Pressable>
  );
}

function getDepartmentDecoration(title: string): { glyph: string; color: string } {
  const name = title.toLowerCase();
  if (/computer|artificial intelligence|data science/.test(name)) return { glyph: "⌘", color: "#9E3549" };
  if (/electrical|electronics|communication/.test(name)) return { glyph: "ϟ", color: "#AD7B39" };
  if (/mechanical|production|industrial/.test(name)) return { glyph: "⚙", color: "#A75242" };
  if (/bio|pharma|chemical|chemistry/.test(name)) return { glyph: "⌬", color: "#4D8072" };
  if (/space|rocket|remote sensing/.test(name)) return { glyph: "✦", color: "#7E63A1" };
  if (/architecture|civil|planning/.test(name)) return { glyph: "▱", color: "#7B879A" };
  if (/mathematics|physics|economics/.test(name)) return { glyph: "∑", color: "#9A6D91" };
  return { glyph: "◈", color: "#8C747B" };
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: "rgba(255,253,250,0.96)",
    borderColor: "rgba(195,148,63,0.42)",
    borderWidth: 1,
    borderLeftWidth: 5,
    borderRadius: 18,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
    minHeight: 64,
    overflow: "hidden",
  },
  decoration: { position: "absolute", right: -19, bottom: -24, width: 103, height: 103, borderRadius: 52, borderWidth: 1, alignItems: "center", justifyContent: "center", opacity: 0.45 },
  decorationGlyph: { fontSize: 52, fontWeight: "700" },
  pressed: {
    opacity: 0.85,
    borderColor: "#A3263B",
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: theme.spacing.sm,
  },
  title: {
    ...theme.typography.cardTitle,
    color: "#29202C",
    flex: 1,
  },
  codeBadge: {
    backgroundColor: "rgba(255,250,234,0.82)",
    borderRadius: theme.radii.sm,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  codeText: {
    ...theme.typography.caption,
    fontSize: 11,
    color: "#A3263B",
    fontWeight: "700",
  },
  locationText: {
    ...theme.typography.caption,
    color: "#675E62",
  },
  summaryText: {
    ...theme.typography.body,
    fontSize: 14,
    lineHeight: 20,
    color: "#51474B",
  },
  previewText: {
    ...theme.typography.caption,
    color: "#675E62",
    lineHeight: 18,
  },
  footerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: theme.spacing.xs,
  },
  metaText: {
    ...theme.typography.caption,
    color: "#675E62",
    fontWeight: "500",
  },
  actionText: {
    ...theme.typography.caption,
    color: "#A3263B",
    fontWeight: "600",
  },
});

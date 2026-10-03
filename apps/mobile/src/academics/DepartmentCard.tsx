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
      style={({ pressed }) => [styles.card, pressed && styles.pressed]}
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
  if (/computer|artificial intelligence|data science/.test(name)) return { glyph: "⌘", color: "#FF3D8D" };
  if (/electrical|electronics|communication/.test(name)) return { glyph: "ϟ", color: "#2DE2E6" };
  if (/mechanical|production|industrial/.test(name)) return { glyph: "⚙", color: "#FF7A45" };
  if (/bio|pharma|chemical|chemistry/.test(name)) return { glyph: "⌬", color: "#5EEAD4" };
  if (/space|rocket|remote sensing/.test(name)) return { glyph: "✦", color: "#A78BFA" };
  if (/architecture|civil|planning/.test(name)) return { glyph: "▱", color: "#60A5FA" };
  if (/mathematics|physics|economics/.test(name)) return { glyph: "∑", color: "#FFD166" };
  return { glyph: "◈", color: "#C084FC" };
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: "rgba(21,16,47,0.92)",
    borderColor: "rgba(124,58,237,0.30)",
    borderWidth: 1,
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
    borderColor: "#FF3D8D",
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: theme.spacing.sm,
  },
  title: {
    ...theme.typography.cardTitle,
    color: "#F8F4FF",
    flex: 1,
  },
  codeBadge: {
    backgroundColor: "rgba(255,61,141,0.14)",
    borderRadius: theme.radii.sm,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  codeText: {
    ...theme.typography.caption,
    fontSize: 11,
    color: "#FF3D8D",
    fontWeight: "700",
  },
  locationText: {
    ...theme.typography.caption,
    color: "#B8AED0",
  },
  summaryText: {
    ...theme.typography.body,
    fontSize: 14,
    lineHeight: 20,
    color: "#DDD4EE",
  },
  previewText: {
    ...theme.typography.caption,
    color: "#B8AED0",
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
    color: "#B8AED0",
    fontWeight: "500",
  },
  actionText: {
    ...theme.typography.caption,
    color: "#FF3D8D",
    fontWeight: "600",
  },
});

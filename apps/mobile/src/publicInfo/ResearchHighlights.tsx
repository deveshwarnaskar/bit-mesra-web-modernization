import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import { openPublicUrl } from "../config/publicExternalLinks";
import type {
  AchievementPresentationModel,
  PublicationPresentationModel,
  ResearcherPresentationModel,
} from "./publicInformationModel";

export interface ResearchHighlightsProps {
  readonly achievements: readonly AchievementPresentationModel[];
  readonly publications: readonly PublicationPresentationModel[];
  readonly researchers: readonly ResearcherPresentationModel[];
}

export function ResearchHighlights({
  achievements,
  publications,
  researchers,
}: ResearchHighlightsProps) {
  return (
    <View style={styles.container}>
      {/* Achievements Section */}
      <View style={styles.section}>
        <Text style={styles.sectionHeader}>Research Achievements & Milestones</Text>
        {achievements.length === 0 ? (
          <Text style={styles.emptyText}>No research achievements currently listed.</Text>
        ) : (
          achievements.map((item) => (
            <View key={item.id} style={styles.itemCard}>
              <View style={styles.itemHeader}>
                <Text style={styles.itemTitle}>{item.title}</Text>
                {item.sourceDateLabel ? (
                  <Text style={styles.dateLabel}>{item.sourceDateLabel}</Text>
                ) : null}
              </View>
              {item.summary ? (
                <Text style={styles.itemSummary}>{item.summary}</Text>
              ) : null}
              {item.sourceCopyText ? (
                <Text style={styles.itemCopy}>{item.sourceCopyText}</Text>
              ) : null}
              {item.sourceLinks && item.sourceLinks.length > 0 ? (
                <View style={styles.linksContainer}>
                  {item.sourceLinks.map((link, idx) => (
                    <Pressable
                      key={`${link.url}-${idx}`}
                      accessibilityRole="link"
                      accessibilityLabel={`Open achievement resource: ${link.label || link.url}`}
                      onPress={() => void openPublicUrl(link.url)}
                    >
                      <Text style={styles.linkText}>
                        {link.label || link.text || link.title || link.url} ↗
                      </Text>
                    </Pressable>
                  ))}
                </View>
              ) : null}
            </View>
          ))
        )}
      </View>

      {/* Publications Section */}
      <View style={styles.section}>
        <Text style={styles.sectionHeader}>Scholarly Publications</Text>
        {publications.length === 0 ? (
          <Text style={styles.emptyText}>No scholarly publications currently listed.</Text>
        ) : (
          publications.map((pub) => (
            <View key={pub.id} style={styles.itemCard}>
              <Text style={styles.itemTitle}>{pub.title}</Text>
              <View style={styles.tagRow}>
                {pub.yearLabel ? (
                  <View style={styles.tag}>
                    <Text style={styles.tagText}>{pub.yearLabel}</Text>
                  </View>
                ) : null}
                {pub.categoryLabel ? (
                  <View style={styles.tag}>
                    <Text style={styles.tagText}>{pub.categoryLabel}</Text>
                  </View>
                ) : null}
              </View>

              {/* Complete citationText with no truncation */}
              <View style={styles.citationBox}>
                <Text style={styles.citationLabel}>Citation:</Text>
                <Text style={styles.citationText}>{pub.citationText}</Text>
              </View>

              {pub.authorsText ? (
                <Text style={styles.authorsText}>Authors: {pub.authorsText}</Text>
              ) : null}

              {pub.sourceCopyText ? (
                <Text style={styles.itemCopy}>{pub.sourceCopyText}</Text>
              ) : null}

              {pub.sourceLinks && pub.sourceLinks.length > 0 ? (
                <View style={styles.linksContainer}>
                  {pub.sourceLinks.map((link, idx) => (
                    <Pressable
                      key={`${link.url}-${idx}`}
                      accessibilityRole="link"
                      accessibilityLabel={`Open publication link: ${link.label || link.url}`}
                      onPress={() => void openPublicUrl(link.url)}
                    >
                      <Text style={styles.linkText}>
                        {link.label || link.text || link.title || link.url} ↗
                      </Text>
                    </Pressable>
                  ))}
                </View>
              ) : null}
            </View>
          ))
        )}
      </View>

      {/* Active Researchers Section */}
      <View style={styles.section}>
        <Text style={styles.sectionHeader}>Active Researchers</Text>
        {researchers.length === 0 ? (
          <Text style={styles.emptyText}>No active researchers currently listed.</Text>
        ) : (
          researchers.map((res) => (
            <View key={res.id} style={styles.itemCard}>
              <Text style={styles.itemTitle}>{res.title}</Text>
              {res.designation ? (
                <Text style={styles.designationText}>{res.designation}</Text>
              ) : null}
              <View style={styles.researchAreasContainer}>
                <Text style={styles.areasLabel}>Research Areas:</Text>
                <View style={styles.areasBadgeRow}>
                  {res.researchAreas.map((area, idx) => (
                    <View key={`${area}-${idx}`} style={styles.areaBadge}>
                      <Text style={styles.areaBadgeText}>{area}</Text>
                    </View>
                  ))}
                </View>
              </View>
            </View>
          ))
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: theme.spacing.lg,
  },
  section: {
    gap: theme.spacing.sm,
  },
  sectionHeader: {
    ...theme.typography.subtitle,
    color: "#FFFFFF",
  },
  emptyText: {
    ...theme.typography.body,
    color: "#AEBBD9",
    fontStyle: "italic",
  },
  itemCard: {
    backgroundColor: "rgba(14, 21, 53, 0.88)",
    borderColor: "rgba(131, 226, 255, 0.31)",
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.xs,
  },
  itemHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: theme.spacing.sm,
  },
  itemTitle: {
    ...theme.typography.cardTitle,
    color: "#FFFFFF",
    flex: 1,
  },
  dateLabel: {
    ...theme.typography.caption,
    color: "#AEBBD9",
    fontWeight: "600",
  },
  itemSummary: {
    ...theme.typography.body,
    color: "#AEBBD9",
    fontSize: 14,
  },
  itemCopy: {
    ...theme.typography.body,
    color: "#DCE5F7",
    fontSize: 14,
    lineHeight: 20,
  },
  tagRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: theme.spacing.xs,
  },
  tag: {
    backgroundColor: "rgba(36, 49, 87, 0.85)",
    borderRadius: theme.radii.sm,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  tagText: {
    ...theme.typography.caption,
    fontSize: 11,
    color: "#AEBBD9",
    fontWeight: "600",
  },
  citationBox: {
    backgroundColor: "rgba(36, 49, 87, 0.85)",
    borderColor: "rgba(131, 226, 255, 0.31)",
    borderWidth: 1,
    borderRadius: theme.radii.md,
    padding: theme.spacing.sm,
    gap: 4,
    marginVertical: 4,
  },
  citationLabel: {
    ...theme.typography.caption,
    fontWeight: "700",
    color: "#AEBBD9",
    fontSize: 11,
  },
  citationText: {
    ...theme.typography.body,
    fontSize: 13,
    lineHeight: 18,
    color: "#DCE5F7",
  },
  authorsText: {
    ...theme.typography.caption,
    color: "#AEBBD9",
  },
  designationText: {
    ...theme.typography.caption,
    color: "#AEBBD9",
    fontWeight: "500",
  },
  researchAreasContainer: {
    marginTop: 4,
    gap: 4,
  },
  areasLabel: {
    ...theme.typography.caption,
    color: "#AEBBD9",
    fontSize: 12,
  },
  areasBadgeRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 6,
  },
  areaBadge: {
    backgroundColor: "rgba(103, 221, 255, 0.18)",
    borderRadius: theme.radii.pill,
    paddingHorizontal: 8,
    paddingVertical: 2,
  },
  areaBadgeText: {
    ...theme.typography.caption,
    fontSize: 11,
    color: "#79E9FF",
    fontWeight: "600",
  },
  linksContainer: {
    marginTop: 4,
    gap: 4,
  },
  linkText: {
    ...theme.typography.caption,
    color: "#79E9FF",
    fontWeight: "600",
    textDecorationLine: "underline",
  },
});

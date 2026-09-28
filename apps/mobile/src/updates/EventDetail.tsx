import { Pressable, StyleSheet, Text, View } from "react-native";
import { openPublicUrl } from "../config/publicExternalLinks";
import { theme } from "../theme";
import type { EventPresentationModel } from "./updatesModel";

interface EventDetailProps {
  readonly event: EventPresentationModel;
  readonly onBack: () => void;
}

export function EventDetail({ event, onBack }: EventDetailProps) {
  return (
    <View style={styles.container}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Back to events list"
        onPress={onBack}
        style={({ pressed }) => [
          styles.backButton,
          pressed && styles.backButtonPressed,
        ]}
      >
        <Text style={styles.backButtonText}>← Back to News & Events</Text>
      </Pressable>

      <View style={styles.card}>
        <Text style={styles.eyebrow}>
          {event.locationLabel || event.location || "EVENT"}
        </Text>
        <Text accessibilityRole="header" style={styles.title}>
          {event.title}
        </Text>

        {event.startsAt || event.endsAt ? (
          <Text style={styles.dateLabel}>
            Schedule: {event.startsAt || ""} {event.endsAt ? `- ${event.endsAt}` : ""}
          </Text>
        ) : null}

        {event.locationLabel ? (
          <Text style={styles.locationText}>Location Label: {event.locationLabel}</Text>
        ) : null}
        {event.location ? (
          <Text style={styles.locationText}>Location: {event.location}</Text>
        ) : null}

        {event.summary ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Summary</Text>
            <Text style={styles.summaryText}>{event.summary}</Text>
          </View>
        ) : null}

        {event.sourceCopyText ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Event Details & Itinerary</Text>
            <Text style={styles.fullSourceCopyText}>
              {event.sourceCopyText}
            </Text>
          </View>
        ) : null}

        {event.relatedDepartments.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Departments</Text>
            {event.relatedDepartments.map((dept) => (
              <Text key={dept.id} style={styles.metaItem}>
                • {dept.title ? `${dept.title} (${dept.id})` : dept.id}
              </Text>
            ))}
          </View>
        ) : null}

        {event.relatedCampuses.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Campuses</Text>
            {event.relatedCampuses.map((campus) => (
              <Text key={campus.id} style={styles.metaItem}>
                • {campus.title ? `${campus.title} (${campus.id})` : campus.id}
              </Text>
            ))}
          </View>
        ) : null}

        {event.relatedDocuments.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Related Documents</Text>
            {event.relatedDocuments.map((doc) => (
              <View key={doc.id} style={styles.docRow}>
                <Text style={styles.docTitle}>
                  {doc.title ? `${doc.title} (${doc.id})` : doc.id}
                </Text>
                {doc.originalUrl ? (
                  <Pressable
                    accessibilityRole="link"
                    accessibilityLabel={`Open document ${doc.title || doc.id} (opens external website)`}
                    onPress={() => {
                      void openPublicUrl(doc.originalUrl);
                    }}
                    style={({ pressed }) => [
                      styles.docOpenButton,
                      pressed && styles.docOpenButtonPressed,
                    ]}
                  >
                    <Text style={styles.docOpenButtonText}>
                      Open Document ↗
                    </Text>
                  </Pressable>
                ) : null}
              </View>
            ))}
          </View>
        ) : null}

        {event.tags.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Tags</Text>
            <View style={styles.tagContainer}>
              {event.tags.map((tag) => (
                <Text key={tag} style={styles.tagBadge}>
                  #{tag}
                </Text>
              ))}
            </View>
          </View>
        ) : null}

        {event.audienceIds.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Audience</Text>
            <Text style={styles.metaItem}>
              {event.audienceIds.join(", ")}
            </Text>
          </View>
        ) : null}

        {event.sourceLinks.length > 0 ? (
          <View style={styles.section}>
            <Text style={styles.sectionHeading}>Source Links</Text>
            {event.sourceLinks.map((link, idx) => (
              <Pressable
                key={`${link.url}-${idx}`}
                accessibilityRole="link"
                accessibilityLabel={`Open source link ${link.label || link.title || link.text || link.url} (opens external website)`}
                onPress={() => {
                  void openPublicUrl(link.url);
                }}
                style={({ pressed }) => [
                  styles.linkButton,
                  pressed && styles.linkButtonPressed,
                ]}
              >
                <Text style={styles.linkText}>Open source link ↗</Text>
                <Text style={styles.metaItem}>URL: {link.url}</Text>
                <Text style={styles.metaItem}>Kind: {link.kind}</Text>
                {link.label ? (
                  <Text style={styles.metaItem}>Label: {link.label}</Text>
                ) : null}
                {link.text ? (
                  <Text style={styles.metaItem}>Text: {link.text}</Text>
                ) : null}
                {link.title ? (
                  <Text style={styles.metaItem}>Title: {link.title}</Text>
                ) : null}
                {link.mimeType ? (
                  <Text style={styles.metaItem}>MIME Type: {link.mimeType}</Text>
                ) : null}
                {link.relatedEntityId ? (
                  <Text style={styles.metaItem}>
                    Related Entity ID: {link.relatedEntityId}
                  </Text>
                ) : null}
              </Pressable>
            ))}
          </View>
        ) : null}

        <View style={styles.provenanceBox}>
          <Text style={styles.provenanceText}>
            Source Provenance Records: {event.provenanceCount}
          </Text>
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: theme.spacing.md,
    marginBottom: theme.spacing.lg,
  },
  backButton: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.md,
    paddingVertical: theme.spacing.md,
    paddingHorizontal: theme.spacing.lg,
    minHeight: 48,
    alignSelf: "flex-start",
    justifyContent: "center",
  },
  backButtonPressed: {
    backgroundColor: theme.colors.border,
  },
  backButtonText: {
    ...theme.typography.caption,
    color: theme.colors.heading,
    fontWeight: "700",
  },
  card: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.xl,
    padding: theme.spacing.lg,
    gap: theme.spacing.md,
  },
  eyebrow: {
    ...theme.typography.eyebrow,
    color: theme.colors.accent,
  },
  title: {
    ...theme.typography.title,
    color: theme.colors.heading,
  },
  dateLabel: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
  locationText: {
    ...theme.typography.body,
    fontWeight: "600",
    color: theme.colors.heading,
  },
  section: {
    gap: theme.spacing.xs,
    marginTop: theme.spacing.xs,
  },
  sectionHeading: {
    ...theme.typography.cardTitle,
    fontSize: 16,
    color: theme.colors.heading,
  },
  summaryText: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
  },
  fullSourceCopyText: {
    ...theme.typography.body,
    color: theme.colors.text,
    lineHeight: 22,
  },
  metaItem: {
    ...theme.typography.body,
    color: theme.colors.textMuted,
  },
  docRow: {
    backgroundColor: theme.colors.surfaceMuted,
    padding: theme.spacing.md,
    borderRadius: theme.radii.md,
    gap: theme.spacing.xs,
  },
  docTitle: {
    ...theme.typography.body,
    fontWeight: "600",
    color: theme.colors.heading,
  },
  docOpenButton: {
    backgroundColor: theme.colors.accent,
    paddingVertical: theme.spacing.xs,
    paddingHorizontal: theme.spacing.md,
    borderRadius: theme.radii.sm,
    minHeight: 44,
    alignItems: "center",
    justifyContent: "center",
    alignSelf: "flex-start",
  },
  docOpenButtonPressed: {
    backgroundColor: theme.colors.accentHover,
  },
  docOpenButtonText: {
    ...theme.typography.caption,
    color: theme.colors.accentContrast,
    fontWeight: "700",
  },
  tagContainer: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: theme.spacing.xs,
  },
  tagBadge: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    backgroundColor: theme.colors.statusNoticeBg,
    paddingHorizontal: theme.spacing.sm,
    paddingVertical: 2,
    borderRadius: theme.radii.sm,
  },
  linkButton: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.md,
    paddingVertical: theme.spacing.sm,
    paddingHorizontal: theme.spacing.md,
    minHeight: 44,
    justifyContent: "center",
    marginBottom: theme.spacing.xs,
  },
  linkButtonPressed: {
    backgroundColor: theme.colors.border,
  },
  linkText: {
    ...theme.typography.caption,
    color: theme.colors.accent,
    fontWeight: "600",
  },
  provenanceBox: {
    borderTopColor: theme.colors.border,
    borderTopWidth: 1,
    paddingTop: theme.spacing.md,
    marginTop: theme.spacing.xs,
  },
  provenanceText: {
    ...theme.typography.caption,
    color: theme.colors.textMuted,
  },
});

import { Pressable, StyleSheet, Text, View } from "react-native";
import { theme } from "../theme";
import { openPublicUrl } from "../config/publicExternalLinks";

export interface PublicContactPanelProps {
  readonly heading?: string;
  readonly locationLabel?: string;
  readonly address?: string;
  readonly city?: string;
  readonly state?: string;
  readonly pincode?: string;
  readonly contactEmail?: string;
  readonly contactPhone?: string;
  readonly websiteUrl?: string;
}

export function PublicContactPanel({
  heading = "Campus Contact Information",
  locationLabel,
  address,
  city,
  state,
  pincode,
  contactEmail,
  contactPhone,
  websiteUrl,
}: PublicContactPanelProps) {
  const addressParts = [address, city, state, pincode].filter(
    (part): part is string => typeof part === "string" && part.trim().length > 0
  );
  const formattedAddress = addressParts.join(", ");

  const hasAnyContact =
    Boolean(locationLabel) ||
    addressParts.length > 0 ||
    Boolean(contactEmail) ||
    Boolean(contactPhone) ||
    Boolean(websiteUrl);

  if (!hasAnyContact) {
    return null;
  }

  return (
    <View style={styles.card}>
      <Text style={styles.heading}>{heading}</Text>

      {locationLabel ? (
        <View style={styles.row}>
          <Text style={styles.label}>Location</Text>
          <Text style={styles.value}>{locationLabel}</Text>
        </View>
      ) : null}

      {formattedAddress.length > 0 ? (
        <View style={styles.row}>
          <Text style={styles.label}>Address</Text>
          <Text style={styles.value}>{formattedAddress}</Text>
        </View>
      ) : null}

      {contactEmail ? (
        <View style={styles.row}>
          <Text style={styles.label}>Email</Text>
          <Pressable
            accessibilityRole="link"
            accessibilityLabel={`Send email to ${contactEmail}`}
            onPress={() => void openPublicUrl(`mailto:${contactEmail}`)}
          >
            <Text style={styles.linkText}>{contactEmail}</Text>
          </Pressable>
        </View>
      ) : null}

      {contactPhone ? (
        <View style={styles.row}>
          <Text style={styles.label}>Phone</Text>
          <Pressable
            accessibilityRole="link"
            accessibilityLabel={`Call ${contactPhone}`}
            onPress={() => void openPublicUrl(`tel:${contactPhone}`)}
          >
            <Text style={styles.linkText}>{contactPhone}</Text>
          </Pressable>
        </View>
      ) : null}

      {websiteUrl ? (
        <View style={styles.row}>
          <Text style={styles.label}>Website</Text>
          <Pressable
            accessibilityRole="link"
            accessibilityLabel={`Visit website ${websiteUrl}`}
            onPress={() => void openPublicUrl(websiteUrl)}
          >
            <Text style={styles.linkText}>{websiteUrl}</Text>
          </Pressable>
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderWidth: 1,
    borderRadius: theme.radii.lg,
    padding: theme.spacing.md,
    gap: theme.spacing.sm,
    marginVertical: theme.spacing.xs,
  },
  heading: {
    ...theme.typography.cardTitle,
    color: theme.colors.heading,
    marginBottom: theme.spacing.xs,
  },
  row: {
    gap: 2,
  },
  label: {
    ...theme.typography.caption,
    fontWeight: "600",
    color: theme.colors.textMuted,
    fontSize: 12,
  },
  value: {
    ...theme.typography.body,
    color: theme.colors.text,
    fontSize: 14,
  },
  linkText: {
    ...theme.typography.body,
    fontSize: 14,
    color: theme.colors.accent,
    textDecorationLine: "underline",
  },
});

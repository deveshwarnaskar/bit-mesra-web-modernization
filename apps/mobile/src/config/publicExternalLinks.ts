import * as Linking from "expo-linking";

/**
 * Hand off a public document or web URL to the system browser.
 * This helper delegates the URL to Expo Linking and stores no session data.
 */
export async function openPublicUrl(url?: string): Promise<void> {
  if (!url || typeof url !== "string") {
    return;
  }
  if (url.trim().length === 0) {
    return;
  }
  await Linking.openURL(url);
}

import * as Linking from "expo-linking";

/**
 * Official BIT Mesra ERP Portal URL.
 * Architect-approved single source of truth for external ERP handoff.
 */
export const OFFICIAL_ERP_URL = "https://erpportal.bitmesra.ac.in/";
export const OFFICIAL_EVENTS_URL = "https://bitmesra.ac.in/events/total/1";

/**
 * Opens the official BIT Mesra ERP portal in the device default browser.
 * Returns false rather than throwing when the external handoff is unavailable.
 */
export async function openOfficialErp(): Promise<boolean> {
  try {
    const supported = await Linking.canOpenURL(OFFICIAL_ERP_URL);
    if (!supported) return false;
    await Linking.openURL(OFFICIAL_ERP_URL);
    return true;
  } catch {
    return false;
  }
}

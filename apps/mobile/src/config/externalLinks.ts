import * as Linking from "expo-linking";

/**
 * Official BIT Mesra ERP Portal URL.
 * Architect-approved single source of truth for external ERP handoff.
 */
export const OFFICIAL_ERP_URL = "https://erpportal.bitmesra.ac.in/";

/**
 * Opens the official BIT Mesra ERP portal in the device default browser.
 * Performs a safe external handoff.
 */
export async function openOfficialErp(): Promise<void> {
  await Linking.openURL(OFFICIAL_ERP_URL);
}

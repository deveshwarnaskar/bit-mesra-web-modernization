import * as Linking from "expo-linking";

const ALLOWED_PUBLIC_SCHEMES = new Set(["https:", "http:", "mailto:", "tel:"]);

function getScheme(url: string): string | null {
  const match = /^([a-zA-Z][a-zA-Z0-9+.-]*):/.exec(url);
  return match ? match[1].toLocaleLowerCase() + ":" : null;
}

/**
 * Hand off a reviewed public URL to the system handler.
 * Invalid, relative, or non-public schemes are rejected without throwing.
 */
export async function openPublicUrl(url?: string): Promise<boolean> {
  if (!url || typeof url !== "string") return false;

  const candidate = url.trim();
  if (!candidate) return false;

  const scheme = getScheme(candidate);
  if (!scheme || !ALLOWED_PUBLIC_SCHEMES.has(scheme)) return false;

  try {
    const supported = await Linking.canOpenURL(candidate);
    if (!supported) return false;
    await Linking.openURL(candidate);
    return true;
  } catch {
    return false;
  }
}

import {
  APPROVED_PUBLIC_ROUTE_PATHS,
  type ApprovedPublicRoutePath,
} from "./publicRoutes";

export const APP_DEEP_LINK_SCHEME = "bitmesra-modernization";

export interface SafePublicDeepLink {
  readonly path: ApprovedPublicRoutePath;
  readonly query: Readonly<Record<string, string>>;
}

const APPROVED_PATHS = new Set<string>(APPROVED_PUBLIC_ROUTE_PATHS);
const MAX_QUERY_VALUE_LENGTH = 200;

function safeQuery(searchParams: URLSearchParams): Readonly<Record<string, string>> {
  const result: Record<string, string> = {};
  for (const [key, value] of searchParams.entries()) {
    if (!/^[a-zA-Z0-9_-]{1,40}$/.test(key)) continue;
    const clean = value.replace(/[\u0000-\u001F\u007F]/g, "")
      .slice(0, MAX_QUERY_VALUE_LENGTH);
    result[key] = clean;
  }
  return Object.freeze(result);
}

export function parseSafePublicDeepLink(input: string): SafePublicDeepLink | null {
  const candidate = input.trim();
  if (!candidate) return null;

  let url: URL;
  if (candidate.startsWith("/")) {
    url = new URL(candidate, "https://prototype.invalid");
  } else {
    try {
      url = new URL(candidate);
    } catch {
      return null;
    }
    if (url.protocol !== APP_DEEP_LINK_SCHEME + ":") return null;
  }

  const path = url.pathname.replace(/\/{2,}/g, "/");
  if (!APPROVED_PATHS.has(path)) return null;

  return {
    path: path as ApprovedPublicRoutePath,
    query: safeQuery(url.searchParams),
  };
}

export function buildPublicDeepLink(path: ApprovedPublicRoutePath): string {
  const cleanPath = path === "/" ? "/" : "/" + path.replace(/^\//, "");
  return APP_DEEP_LINK_SCHEME + "://" + cleanPath;
}

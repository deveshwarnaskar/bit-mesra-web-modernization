export type ConnectivityHint = "online" | "offline" | "unknown";
export type ContentRuntimeState =
  | "loading"
  | "ready"
  | "offline-cached"
  | "offline-empty"
  | "error";

export interface ContentRuntimeInput {
  readonly connectivity: ConnectivityHint;
  readonly hasCachedContent: boolean;
  readonly isLoading: boolean;
  readonly hasError: boolean;
}

export function readConnectivityHint(): ConnectivityHint {
  const globalWithNavigator = globalThis as typeof globalThis & {
    navigator?: { readonly onLine?: unknown };
  };
  const online = globalWithNavigator.navigator?.onLine;
  if (typeof online !== "boolean") return "unknown";
  return online ? "online" : "offline";
}

export function deriveContentRuntimeState(
  input: ContentRuntimeInput
): ContentRuntimeState {
  if (input.isLoading) return "loading";
  if (input.hasError && !input.hasCachedContent) return "error";
  if (input.connectivity === "offline") {
    return input.hasCachedContent ? "offline-cached" : "offline-empty";
  }
  if (input.hasError) return input.hasCachedContent ? "offline-cached" : "error";
  return "ready";
}

/**
 * Shared design tokens for the BIT Mesra mobile prototype.
 *
 * Existing neutral tokens remain stable for non-home surfaces. MOB-013 adds a
 * dedicated cinematic home palette so the redesign does not silently restyle
 * every public-information screen at once.
 */
export const theme = {
  colors: {
    background: "#f8fafc",
    surface: "#ffffff",
    surfaceMuted: "#f1f5f9",
    border: "#cbd5e1",
    borderStrong: "#94a3b8",
    heading: "#0f172a",
    text: "#1e293b",
    textMuted: "#475569",
    accent: "#1d4ed8",
    accentHover: "#1e40af",
    accentContrast: "#ffffff",
    focus: "#0284c7",
    statusReadyBg: "#dcfce7",
    statusReadyText: "#166534",
    statusNoticeBg: "#e0f2fe",
    statusNoticeText: "#0369a1",
    statusErrorBg: "#fee2e2",
    statusErrorText: "#b91c1c",
  },
  home: {
    canvas: "#050814",
    canvasElevated: "#081020",
    panel: "#0b1428",
    panelElevated: "#101d36",
    glass: "rgba(16, 29, 54, 0.78)",
    hairline: "rgba(176, 196, 230, 0.18)",
    text: "#f8fbff",
    textMuted: "#aab9d3",
    electric: "#5b7cff",
    electricBright: "#8aa5ff",
    cyan: "#38d7ff",
    cyanSoft: "rgba(56, 215, 255, 0.16)",
    warm: "#ffb36a",
    success: "#69e8b6",
    shadow: "#01040d",
  },
  spacing: {
    xs: 4,
    sm: 8,
    md: 16,
    lg: 24,
    xl: 32,
    xxl: 48,
  },
  radii: {
    sm: 4,
    md: 8,
    lg: 12,
    xl: 16,
    xxl: 24,
    pill: 9999,
  },
  typography: {
    eyebrow: {
      fontSize: 12,
      fontWeight: "700" as const,
      letterSpacing: 1.1,
      lineHeight: 16,
    },
    display: {
      fontSize: 42,
      fontWeight: "800" as const,
      letterSpacing: -1.2,
      lineHeight: 46,
    },
    title: {
      fontSize: 28,
      fontWeight: "700" as const,
      lineHeight: 34,
    },
    subtitle: {
      fontSize: 20,
      fontWeight: "700" as const,
      lineHeight: 26,
    },
    cardTitle: {
      fontSize: 17,
      fontWeight: "600" as const,
      lineHeight: 22,
    },
    body: {
      fontSize: 15,
      fontWeight: "400" as const,
      lineHeight: 22,
    },
    caption: {
      fontSize: 13,
      fontWeight: "400" as const,
      lineHeight: 18,
    },
  },
} as const;

export type Theme = typeof theme;

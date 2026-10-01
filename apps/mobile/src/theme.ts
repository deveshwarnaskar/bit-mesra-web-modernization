/**
 * Shared design tokens for the BIT Mesra mobile prototype.
 *
 * Aligns with the web design system's neutral, accessible color palette
 * and WCAG 2.2 AA contrast targets.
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
    pill: 9999,
  },
  typography: {
    eyebrow: {
      fontSize: 12,
      fontWeight: "700" as const,
      letterSpacing: 1.1,
      lineHeight: 16,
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

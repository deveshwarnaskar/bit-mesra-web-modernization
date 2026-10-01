import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webRoot = path.resolve(__dirname, "..");
const globalsCssPath = path.join(webRoot, "app/globals.css");
const packageJsonPath = path.join(webRoot, "package.json");

const cssContent = fs.readFileSync(globalsCssPath, "utf-8");

// 1. Tailwind CSS Import
test("design-tokens - globals.css imports Tailwind CSS v4", () => {
  assert.ok(
    cssContent.includes('@import "tailwindcss";') || cssContent.includes("@import 'tailwindcss';"),
    "globals.css must import tailwindcss"
  );
});

// 2. Semantic Color Tokens
test("design-tokens - defines required semantic color token family", () => {
  const requiredColors = [
    "--color-page",
    "--color-surface",
    "--color-surface-muted",
    "--color-text",
    "--color-text-muted",
    "--color-heading",
    "--color-border",
    "--color-border-strong",
    "--color-accent",
    "--color-accent-hover",
    "--color-accent-contrast",
    "--color-focus",
    "--color-success",
    "--color-warning",
    "--color-danger",
  ];

  for (const token of requiredColors) {
    assert.ok(
      cssContent.includes(`${token}:`),
      `globals.css must define semantic color token: ${token}`
    );
  }
});

// 3. Accessible Focus State Tokens
test("design-tokens - defines accessible focus-ring token family", () => {
  const focusTokens = [
    "--color-focus",
    "--focus-ring-color",
    "--focus-ring-width",
    "--focus-ring-offset",
  ];

  for (const token of focusTokens) {
    assert.ok(
      cssContent.includes(`${token}:`),
      `globals.css must define focus token: ${token}`
    );
  }
});

// 4. Typography Scale Tokens
test("design-tokens - defines restrained typography scale and weights", () => {
  const typeTokens = [
    "--font-size-body-xs",
    "--font-size-body-sm",
    "--font-size-body-md",
    "--font-size-body-lg",
    "--font-size-heading-sm",
    "--font-size-heading-md",
    "--font-size-heading-lg",
    "--font-size-heading-xl",
    "--line-height-heading",
    "--line-height-normal",
    "--line-height-relaxed",
    "--font-weight-normal",
    "--font-weight-medium",
    "--font-weight-semibold",
    "--font-weight-bold",
  ];

  for (const token of typeTokens) {
    assert.ok(
      cssContent.includes(`${token}:`),
      `globals.css must define typography token: ${token}`
    );
  }
});

// 5. Spacing Scale Tokens
test("design-tokens - defines restrained spacing scale tokens", () => {
  const spacingTokens = [
    "--spacing-xs",
    "--spacing-sm",
    "--spacing-md",
    "--spacing-lg",
    "--spacing-xl",
    "--spacing-2xl",
    "--spacing-3xl",
  ];

  for (const token of spacingTokens) {
    assert.ok(
      cssContent.includes(`${token}:`),
      `globals.css must define spacing token: ${token}`
    );
  }
});

// 6. Radii Tokens
test("design-tokens - defines restrained semantic radii tokens", () => {
  const radiusTokens = [
    "--radius-sm",
    "--radius-md",
    "--radius-lg",
    "--radius-pill",
  ];

  for (const token of radiusTokens) {
    assert.ok(
      cssContent.includes(`${token}:`),
      `globals.css must define radius token: ${token}`
    );
  }
});

// 7. Elevation / Shadow Tokens
test("design-tokens - defines minimal shadow tokens", () => {
  const shadowTokens = [
    "--shadow-subtle",
    "--shadow-raised",
  ];

  for (const token of shadowTokens) {
    assert.ok(
      cssContent.includes(`${token}:`),
      `globals.css must define shadow token: ${token}`
    );
  }
});

// 8. Container Width Tokens
test("design-tokens - defines layout container width tokens", () => {
  const containerTokens = [
    "--container-narrow",
    "--container-standard",
    "--container-wide",
  ];

  for (const token of containerTokens) {
    assert.ok(
      cssContent.includes(`${token}:`),
      `globals.css must define container token: ${token}`
    );
  }
});

// 9. Tailwind v4 @theme integration
test("design-tokens - maps semantic tokens into Tailwind @theme block", () => {
  assert.ok(
    cssContent.includes("@theme"),
    "globals.css must declare a Tailwind @theme block"
  );
  assert.ok(
    cssContent.includes("--color-page: var(--color-page);"),
    "@theme must map semantic colors"
  );
  assert.ok(
    cssContent.includes("--color-accent: var(--color-accent);"),
    "@theme must map accent color"
  );
});

// 10. Token Uniqueness
test("design-tokens - token definitions in :root are unique", () => {
  const rootMatch = cssContent.match(/:root\s*\{([\s\S]*?)\}/);
  assert.ok(rootMatch, ":root rule must exist in globals.css");

  const lines = rootMatch[1].split("\n");
  const tokenNames = [];
  for (const line of lines) {
    const trimmed = line.trim();
    if (trimmed.startsWith("--")) {
      const name = trimmed.split(":")[0].trim();
      tokenNames.push(name);
    }
  }

  const uniqueNames = new Set(tokenNames);
  assert.equal(
    tokenNames.length,
    uniqueNames.size,
    `Duplicate tokens detected in :root: ${tokenNames.filter((t, i) => tokenNames.indexOf(t) !== i).join(", ")}`
  );
});

// 11. Invariant: No External Web Font Imports
test("design-tokens - invariant: no external font imports", () => {
  assert.ok(
    !cssContent.includes("fonts.googleapis.com") &&
      !cssContent.includes("fonts.gstatic.com") &&
      !cssContent.match(/@import\s+url\(['"]?http/i),
    "globals.css must not import external web fonts"
  );
});

// 12. Invariant: No Global Outline Removal
test("design-tokens - invariant: no global outline:none or outline:0", () => {
  assert.ok(
    !cssContent.match(/[*\s]outline\s*:\s*none/i) &&
      !cssContent.match(/[*\s]outline\s*:\s*0[;\s]/i),
    "globals.css must not remove outlines globally"
  );
});

// 13. Invariant: No Arbitrary Official Brand Claims
test("design-tokens - invariant: no arbitrary official brand claims in comments", () => {
  const lower = cssContent.toLowerCase();
  assert.ok(
    !lower.includes("official bit branding") &&
      !lower.includes("official color of bit mesra"),
    "Tokens must be documented as brand-neutral prototype baseline"
  );
});

// 14. Invariant: No Incomplete Dark-Mode Split
test("design-tokens - invariant: no uncoordinated automatic prefers-color-scheme block", () => {
  assert.ok(
    !cssContent.includes("@media (prefers-color-scheme: dark)"),
    "globals.css must maintain a coherent light prototype baseline rather than an incomplete dark split"
  );
});

// 15. Invariant: No New Runtime Dependencies in package.json
test("design-tokens - invariant: package.json dependencies remain unchanged", () => {
  const pkg = JSON.parse(fs.readFileSync(packageJsonPath, "utf-8"));
  const expectedDeps = ["next", "react", "react-dom", "sanitize-html"];
  const actualDeps = Object.keys(pkg.dependencies || {});
  assert.deepEqual(
    actualDeps.sort(),
    expectedDeps.sort(),
    "No new runtime dependencies may be added"
  );
});

// 16. Tailwind v4 @theme font-size namespace mappings (--text-body-*)
test("design-tokens - @theme contains --text-body-* font-size mappings", () => {
  const themeMatch = cssContent.match(/@theme\s*(?:inline\s*)?\{([\s\S]*?)\}/);
  assert.ok(themeMatch, "globals.css must declare an @theme block");
  const themeBlock = themeMatch[1];

  const bodySizes = ["xs", "sm", "md", "lg"];
  for (const size of bodySizes) {
    const token = `--text-body-${size}`;
    assert.ok(
      themeBlock.includes(`${token}: var(--font-size-body-${size});`),
      `@theme must map ${token} to var(--font-size-body-${size})`
    );
  }
});

// 17. Tailwind v4 @theme font-size namespace mappings (--text-heading-*)
test("design-tokens - @theme contains --text-heading-* font-size mappings", () => {
  const themeMatch = cssContent.match(/@theme\s*(?:inline\s*)?\{([\s\S]*?)\}/);
  assert.ok(themeMatch, "globals.css must declare an @theme block");
  const themeBlock = themeMatch[1];

  const headingSizes = ["sm", "md", "lg", "xl"];
  for (const size of headingSizes) {
    const token = `--text-heading-${size}`;
    assert.ok(
      themeBlock.includes(`${token}: var(--font-size-heading-${size});`),
      `@theme must map ${token} to var(--font-size-heading-${size})`
    );
  }
});

// 18. Invariant: Absence of incorrect --font-body-* in @theme
test("design-tokens - @theme does not contain incorrect --font-body-* font-size mappings", () => {
  const themeMatch = cssContent.match(/@theme\s*(?:inline\s*)?\{([\s\S]*?)\}/);
  assert.ok(themeMatch, "globals.css must declare an @theme block");
  const themeBlock = themeMatch[1];

  assert.ok(
    !themeBlock.includes("--font-body-"),
    "@theme must not contain incorrect --font-body-* mappings for font sizes"
  );
});

// 19. Invariant: Absence of incorrect --font-heading-* in @theme
test("design-tokens - @theme does not contain incorrect --font-heading-* font-size mappings", () => {
  const themeMatch = cssContent.match(/@theme\s*(?:inline\s*)?\{([\s\S]*?)\}/);
  assert.ok(themeMatch, "globals.css must declare an @theme block");
  const themeBlock = themeMatch[1];

  assert.ok(
    !themeBlock.includes("--font-heading-"),
    "@theme must not contain incorrect --font-heading-* mappings for font sizes"
  );
});

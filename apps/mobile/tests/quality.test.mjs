import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const mobileRoot = path.resolve(__dirname, "..");

function read(relativePath) {
  return fs.readFileSync(path.join(mobileRoot, relativePath), "utf8");
}

test("1. root layout has a crash-safe app error boundary", () => {
  const layout = read("app/_layout.tsx");
  const boundary = read("src/quality/AppErrorBoundary.tsx");

  assert.ok(layout.includes("AppErrorBoundary"));
  assert.ok(layout.includes("<AppErrorBoundary>"));
  assert.ok(boundary.includes("getDerivedStateFromError"));
  assert.ok(boundary.includes('accessibilityLiveRegion="assertive"'));
  assert.ok(boundary.includes('accessibilityRole="header"'));
  assert.ok(boundary.includes('accessibilityRole="button"'));
  assert.ok(boundary.includes("minHeight: 48"));
  assert.ok(!boundary.includes("error.message"));
  assert.ok(!boundary.includes("error.stack"));
  assert.ok(!boundary.includes("fetch("));
});

test("2. ERP handoff is external, guarded, and failure-accessible", () => {
  const external = read("src/config/externalLinks.ts");
  const card = read("src/home/ErpCard.tsx");

  assert.ok(
    external.includes(
      'OFFICIAL_ERP_URL = "https://erpportal.bitmesra.ac.in/"'
    )
  );
  assert.ok(external.includes("Linking.canOpenURL"));
  assert.ok(external.includes("Linking.openURL"));
  assert.ok(external.includes("return false"));
  assert.ok(external.includes("catch"));
  assert.ok(!external.includes("fetch("));
  assert.ok(!external.includes("WebView"));

  assert.ok(card.includes("Student Login / ERP"));
  assert.ok(card.includes("Sign-in remains on the official external system."));
  assert.ok(card.includes("accessibilityState"));
  assert.ok(card.includes('accessibilityLiveRegion="assertive"'));
  assert.ok(card.includes('accessibilityRole="alert"'));
  assert.ok(card.includes("handoffFailed"));
  assert.ok(card.includes("minHeight: 48"));
});

test("3. public external links reject executable and relative schemes", () => {
  const links = read("src/config/publicExternalLinks.ts");

  assert.ok(
    links.includes(
      'new Set(["https:", "http:", "mailto:", "tel:"])'
    )
  );
  assert.ok(links.includes("Linking.canOpenURL"));
  assert.ok(links.includes("Linking.openURL"));
  assert.ok(links.includes("return false"));
  assert.ok(!links.includes('"javascript:"'));
  assert.ok(!links.includes('"data:"'));
  assert.ok(!links.includes("WebView"));
  assert.ok(!links.includes("fetch("));
});

test("4. mobile config requests no protected-device permissions", () => {
  const appJson = JSON.parse(read("app.json"));
  const android = appJson.expo.android ?? {};
  const ios = appJson.expo.ios ?? {};

  assert.equal(android.permissions, undefined);
  assert.deepEqual(
    [...(android.blockedPermissions ?? [])].sort(),
    [
      "android.permission.READ_EXTERNAL_STORAGE",
      "android.permission.SYSTEM_ALERT_WINDOW",
      "android.permission.VIBRATE",
      "android.permission.WRITE_EXTERNAL_STORAGE",
    ].sort()
  );
  assert.equal(ios.infoPlist, undefined);
  assert.equal(appJson.expo.extra.prototype, true);
  assert.equal(appJson.expo.extra.contentMode, "real-normalized-snapshot-v2");
});

test("5. dependency surface stays bounded and analytics-free", () => {
  const pkg = JSON.parse(read("package.json"));
  const dependencies = pkg.dependencies ?? {};

  assert.equal(dependencies.fflate, "0.8.3");
  for (const forbidden of [
    "axios",
    "react-native-webview",
    "@react-native-async-storage/async-storage",
    "expo-secure-store",
    "@sentry/react-native",
    "@segment/analytics-react-native",
    "@react-native-firebase/analytics",
  ]) {
    assert.equal(dependencies[forbidden], undefined, forbidden);
  }
});

test("6. compressed snapshot keeps the reviewed data identity and size guard", () => {
  const manifest = JSON.parse(
    read("src/content/realSnapshotData/manifest.json")
  );

  assert.equal(manifest.projectionVersion, 2);
  assert.equal(manifest.compressionFormat, "gzip-base64-v1");
  assert.equal(manifest.entityCount, 3883);
  assert.equal(
    manifest.sourceSnapshotSha256,
    "77ddf8792d68ed1ca78460fbb88b3bbdac66b73ec4eef551a9504f36f78d574b"
  );
  assert.ok(manifest.encodedCollectionBytes < 32_000_000);
  assert.ok(manifest.encodedSearchIndexBytes < 2_600_000);
});


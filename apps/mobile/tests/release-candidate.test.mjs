import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const mobileRoot = path.resolve(__dirname, "..");
const repoRoot = path.resolve(mobileRoot, "../..");

const appJson = JSON.parse(
  fs.readFileSync(path.join(mobileRoot, "app.json"), "utf8")
);
const workflow = fs.readFileSync(
  path.join(repoRoot, ".github/workflows/mobile-android-rc.yml"),
  "utf8"
);
const releaseDoc = fs.readFileSync(
  path.join(mobileRoot, "RELEASE_CANDIDATE.md"),
  "utf8"
);
const externalLinks = fs.readFileSync(
  path.join(mobileRoot, "src/config/externalLinks.ts"),
  "utf8"
);

test("1. MOB-012 RC identity is explicit and prototype-owned", () => {
  assert.equal(appJson.expo.name, "BIT Mesra V4 Colour Play");
  assert.equal(appJson.expo.version, "0.1.0");
  assert.equal(
    appJson.expo.android.package,
    "com.deveshwarnaskar.bitmesraprototype.v4"
  );
  assert.equal(appJson.expo.android.versionCode, 5);
  assert.equal(appJson.expo.extra.prototype, true);
  assert.equal(appJson.expo.extra.releaseCandidate, "MOB-016-V4-COLOUR-PLAY");
});

test("2. unneeded sensitive Android permissions are explicitly blocked", () => {
  assert.deepEqual(
    [...appJson.expo.android.blockedPermissions].sort(),
    [
      "android.permission.READ_EXTERNAL_STORAGE",
      "android.permission.SYSTEM_ALERT_WINDOW",
      "android.permission.VIBRATE",
      "android.permission.WRITE_EXTERNAL_STORAGE",
    ].sort()
  );
});

test("3. RC workflow builds Android 36 release APK and verifies it", () => {
  for (const expected of [
    '"platforms;android-36"',
    '"build-tools;36.0.0"',
    "expo prebuild --platform android --clean --no-install",
    ":app:assembleRelease",
    "-PreactNativeArchitectures=arm64-v8a",
    "apksigner",
    "aapt",
    "sha256sum",
    "actions/upload-artifact@v4",
    "bit-mesra-mobile-V4-COLOUR-PLAY-arm64-v8a",
  ]) {
    assert.ok(workflow.includes(expected), expected);
  }
});

test("4. RC workflow enforces source and final-APK permission boundaries", () => {
  assert.ok(workflow.includes("android.permission.INTERNET"));
  assert.ok(
    workflow.includes("Unexpected active source-manifest permissions")
  );
  assert.ok(workflow.includes("Unexpected effective APK permissions"));
  assert.ok(
    workflow.includes(
      "com.deveshwarnaskar.bitmesraprototype.v4.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION"
    )
  );
  assert.ok(workflow.includes("dump permissions"));
  assert.ok(workflow.includes("android/app/src/main/AndroidManifest.xml"));
  assert.ok(workflow.includes("tools_node"));
});

test("5. RC workflow requires no store or EAS credentials", () => {
  assert.ok(!workflow.includes("eas build"));
  assert.ok(!workflow.includes("play.google.com"));
  assert.ok(!workflow.includes("google-play"));
  assert.ok(!workflow.includes("secrets."));
});

test("6. ERP remains an official external handoff, not an in-app backend", () => {
  assert.ok(
    externalLinks.includes(
      'OFFICIAL_ERP_URL = "https://erpportal.bitmesra.ac.in/"'
    )
  );
  assert.ok(
    releaseDoc.includes("does **not** implement the inside of the BIT ERP")
  );
  assert.ok(releaseDoc.includes("No ERP password"));
  assert.ok(releaseDoc.includes("official backend/API/SSO contract"));
});

test("7. RC documentation discloses prototype signing and install scope", () => {
  assert.ok(releaseDoc.includes("debug keystore"));
  assert.ok(releaseDoc.includes("not** Play Store production signing"));
  assert.ok(releaseDoc.includes("Owner-test checklist"));
  assert.ok(releaseDoc.includes("MOB-016-V4-COLOUR-PLAY"));
  assert.ok(releaseDoc.includes("arm64-v8a"));
});

import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";

const packageJson = JSON.parse(
  await readFile(new URL("../package.json", import.meta.url), "utf8"),
);
const appJson = JSON.parse(
  await readFile(new URL("../app.json", import.meta.url), "utf8"),
);
const homeSource = await readFile(
  new URL("../app/index.tsx", import.meta.url),
  "utf8",
);

test("foundation uses Expo and strict verification scripts", () => {
  assert.match(packageJson.dependencies.expo, /^~57\./);
  assert.equal(packageJson.scripts.lint, "eslint . --max-warnings=0");
  assert.equal(packageJson.scripts.typecheck, "tsc --noEmit");
  assert.match(packageJson.scripts.test, /tests\/foundation\.test\.mjs/);
  assert.equal(packageJson.main, "expo-router/entry");
});

test("prototype identity is explicit and does not claim official status", () => {
  assert.equal(appJson.expo.name, "BIT Mesra Modernization Prototype");
  assert.equal(appJson.expo.extra.prototype, true);
  assert.equal(appJson.expo.extra.contentMode, "real-normalized-snapshot-v2");
  assert.match(homeSource, /UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE/);
});

test("foundation keeps protected systems out of the application", () => {
  assert.match(homeSource, /protected and private systems remain external/i);
  assert.doesNotMatch(homeSource, /password|credential input|login form/i);
});

test("android and deep-link identifiers use prototype-owned namespace", () => {
  assert.equal(
    appJson.expo.android.package,
    "com.deveshwarnaskar.bitmesraprototype",
  );
  assert.equal(appJson.expo.scheme, "bitmesra-modernization");
  assert.deepEqual(appJson.expo.plugins, ["expo-router"]);
});

test("TypeScript remains strict", async () => {
  const tsConfig = JSON.parse(
    await readFile(new URL("../tsconfig.json", import.meta.url), "utf8"),
  );
  assert.equal(tsConfig.compilerOptions.strict, true);
});

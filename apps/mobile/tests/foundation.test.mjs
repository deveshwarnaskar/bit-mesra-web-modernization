import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";

const packageJson = JSON.parse(
  await readFile(new URL("../package.json", import.meta.url), "utf8"),
);
const appJson = JSON.parse(
  await readFile(new URL("../app.json", import.meta.url), "utf8"),
);
const appSource = await readFile(
  new URL("../App.tsx", import.meta.url),
  "utf8",
);

test("foundation uses Expo and strict verification scripts", () => {
  assert.match(packageJson.dependencies.expo, /^~57\./);
  assert.equal(packageJson.scripts.lint, "eslint . --max-warnings=0");
  assert.equal(packageJson.scripts.typecheck, "tsc --noEmit");
  assert.equal(packageJson.scripts.test, "node --test tests/foundation.test.mjs");
});

test("prototype identity is explicit and does not claim official status", () => {
  assert.equal(appJson.expo.name, "BIT Mesra Modernization Prototype");
  assert.equal(appJson.expo.extra.prototype, true);
  assert.equal(appJson.expo.extra.contentMode, "synthetic-fixtures");
  assert.match(appSource, /UNOFFICIAL PUBLIC-INFORMATION PROTOTYPE/);
});

test("foundation keeps protected systems out of the application", () => {
  assert.match(appSource, /no private student or\s+staff systems are included/i);
  assert.doesNotMatch(appSource, /password|credential input|login form/i);
});

test("android and deep-link identifiers use prototype-owned namespace", () => {
  assert.equal(
    appJson.expo.android.package,
    "com.deveshwarnaskar.bitmesraprototype",
  );
  assert.equal(appJson.expo.scheme, "bitmesra-modernization");
});

test("TypeScript remains strict", async () => {
  const tsConfig = JSON.parse(
    await readFile(new URL("../tsconfig.json", import.meta.url), "utf8"),
  );
  assert.equal(tsConfig.compilerOptions.strict, true);
});
